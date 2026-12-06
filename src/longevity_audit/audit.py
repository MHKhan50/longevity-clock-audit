"""The audit. Population: adults 20-79 at examination, eligible for mortality linkage, with all nine biomarkers.
Outcome: death from any cause within 10 years of examination (PERMTH_EXM <= 120 months). People alive but followed
for less than 10 years are excluded from the 10-year outcome and kept for the C-index (full follow-up).

Split 70/30 by person (seed). Everything that is fitted (Ridge clock, logistic models, gap-on-age regressions) is
fitted on the training part only. PhenoAge itself is a published equation and is not refitted.

Models for death, each a logistic regression on the training part:
  age            age
  age_sex        age + sex
  phenoage       PhenoAge + sex                    (biological age replaces chronological age)
  age_sex_pagap  age + sex + PhenoAge gap, residualised on age
  age_sex_rgap   age + sex + Ridge-clock gap, residualised on age
  age_sex_bgap   age + sex + boosted-tree clock gap, residualised on age (a non-linear age clock)
  age_sex_bio    age + sex + the nine biomarkers   (fitted for death directly; the upper reference)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import brier_score_loss, mean_absolute_error, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .clocks import FEATURES, make_ridge, phenotypic_age, ridge_features

RACE = {1: "Mexican American", 2: "Other Hispanic", 3: "Non-Hispanic White", 4: "Non-Hispanic Black", 5: "Other"}


def c_index(time, event, score) -> float:
    """Harrell's C: among comparable pairs (the earlier time is a death), share where the earlier death has the
    higher score. Ties in score count one half."""
    time, event, score = map(np.asarray, (time, event, score))
    o = np.argsort(time); t, e, s = time[o], event[o], score[o]
    num = den = 0.0
    for i in np.where(e == 1)[0]:
        later = t > t[i]
        den += later.sum()
        num += (s[i] > s[later]).sum() + 0.5 * (s[i] == s[later]).sum()
    return float(num / den)


def ece(y, p, bins: int = 10) -> float:
    q = np.quantile(p, np.linspace(0, 1, bins + 1)); idx = np.clip(np.searchsorted(q, p, side="right") - 1, 0, bins - 1)
    return float(sum(abs(y[idx == b].mean() - p[idx == b].mean()) * (idx == b).mean() for b in range(bins) if (idx == b).any()))


def cal_slope(y, p) -> float:
    lo = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    return float(LogisticRegression(C=1e4, max_iter=1000).fit(lo.reshape(-1, 1), y).coef_[0, 0])


def prepare(df: pd.DataFrame) -> Dict:
    d = df[(df.RIDAGEYR >= 20) & (df.RIDAGEYR < 80) & (df.ELIGSTAT == 1)].copy()
    n_adults = len(d)
    d["complete"] = d[FEATURES].notna().all(1) & (d.LBXCRP > 0)
    d["died"] = d.MORTSTAT == 1
    d["dead10"] = np.where(d.died & (d.PERMTH_EXM <= 120), 1, np.where(d.PERMTH_EXM >= 120, 0, np.nan))
    return {"all": d, "n_adults_eligible": n_adults}


def run(df: pd.DataFrame, out_dir: str = "results", seed: int = 42, n_boot: int = 1000) -> Dict:
    P = prepare(df); d = P["all"]
    res = {"population": {"adults_20_79_eligible": P["n_adults_eligible"], "complete_biomarkers": int(d.complete.sum()),
                          "deaths_any_time": int(d.died.sum())}}
    # Missingness: who is dropped, and are they different?
    res["missingness"] = {c: float(d[c].isna().mean()) for c in FEATURES}
    k10 = d.dead10.notna()
    res["missingness"]["10y_mortality_complete"] = float(d.loc[k10 & d.complete, "dead10"].mean())
    res["missingness"]["10y_mortality_incomplete"] = float(d.loc[k10 & ~d.complete, "dead10"].mean())
    res["missingness"]["age_complete"] = float(d.loc[d.complete, "RIDAGEYR"].mean())
    res["missingness"]["age_incomplete"] = float(d.loc[~d.complete, "RIDAGEYR"].mean())
    # Shortcut test: does "the panel is incomplete" predict death beyond age and sex? (all adults with an outcome)
    k = d[k10].assign(sex=(d.RIAGENDR == 2).astype(float), incomplete=(~d.complete).astype(float))
    if k.incomplete.nunique() == 2:
        k = k.assign(age10=k.RIDAGEYR / 10)
        m1 = LogisticRegression(max_iter=2000).fit(k[["age10", "sex", "incomplete"]], k.dead10.astype(int))
        res["missingness"]["incomplete_log_odds_adjusted"] = float(m1.coef_[0][2])
        res["missingness"]["incomplete_odds_ratio_adjusted"] = float(np.exp(m1.coef_[0][2]))

    c = d[d.complete].copy()
    c["sex"] = (c.RIAGENDR == 2).astype(float)
    c["phenoage"] = phenotypic_age(c)
    tr_idx, te_idx = train_test_split(c.index, test_size=0.3, random_state=seed)
    tr, te = c.loc[tr_idx].copy(), c.loc[te_idx].copy()
    ridge = make_ridge().fit(ridge_features(tr), tr.RIDAGEYR)
    hgb = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=seed).fit(ridge_features(tr), tr.RIDAGEYR)
    for x in (tr, te):
        x["ridgeage"] = ridge.predict(ridge_features(x))
        x["boostage"] = hgb.predict(ridge_features(x))
    # Age gaps, raw and residualised on chronological age (fitted on training rows).
    for col in ("phenoage", "ridgeage", "boostage"):
        lr = LinearRegression().fit(tr[["RIDAGEYR"]], tr[col])
        for x in (tr, te):
            x[col + "_gap"] = x[col] - x.RIDAGEYR
            x[col + "_resid"] = x[col] - lr.predict(x[["RIDAGEYR"]])
    res["clocks"] = {}
    for col in ("phenoage", "ridgeage", "boostage"):
        g = te[col] - te.RIDAGEYR
        res["clocks"][col] = {"mae_vs_age": float(mean_absolute_error(te.RIDAGEYR, te[col])),
                              "corr_with_age": float(np.corrcoef(te.RIDAGEYR, te[col])[0, 1]),
                              "mean_gap": float(g.mean()),
                              "gap_slope_on_age": float(np.polyfit(te.RIDAGEYR, g, 1)[0])}
    models = {"age": ["RIDAGEYR"], "age_sex": ["RIDAGEYR", "sex"], "phenoage": ["phenoage", "sex"],
              "age_sex_pagap": ["RIDAGEYR", "sex", "phenoage_resid"], "age_sex_rgap": ["RIDAGEYR", "sex", "ridgeage_resid"],
              "age_sex_bgap": ["RIDAGEYR", "sex", "boostage_resid"],
              "age_sex_bio": ["RIDAGEYR", "sex"] + FEATURES}
    trk, tek = tr[tr.dead10.notna()], te[te.dead10.notna()]
    def feats(x, cols):
        X = x[cols].copy()
        if "LBXCRP" in X: X["LBXCRP"] = np.log(X["LBXCRP"])
        return X.values
    preds, lin = {}, {}
    for name, cols in models.items():
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(feats(trk, cols), trk.dead10.astype(int))
        preds[name] = m.predict_proba(feats(tek, cols))[:, 1]
        lin[name] = m.decision_function(feats(te, cols))
    y = tek.dead10.values.astype(int); w = tek.WTMEC_COMB.values
    res["test"] = {"n_10y": int(len(tek)), "deaths_10y": int(y.sum()), "n_cindex": int(len(te)),
                   "deaths_cindex": int(te.died.sum())}
    res["models"] = {}
    for name in models:
        p = preds[name]
        res["models"][name] = {"auc_10y": float(roc_auc_score(y, p)), "auc_10y_weighted": float(roc_auc_score(y, p, sample_weight=w)),
                               "c_index": c_index(te.PERMTH_EXM.values, te.died.astype(int).values, lin[name]),
                               "brier": float(brier_score_loss(y, p)), "ece": ece(y, p), "calibration_slope": cal_slope(y, p)}
    # Bootstrap over test people: AUC gain over age + sex.
    r = np.random.default_rng(seed); B = r.integers(0, len(y), (n_boot, len(y)))
    base = preds["age_sex"]
    res["delta_auc_vs_age_sex"] = {}
    for name in ("phenoage", "age_sex_pagap", "age_sex_rgap", "age_sex_bgap", "age_sex_bio"):
        dd = [roc_auc_score(y[b], preds[name][b]) - roc_auc_score(y[b], base[b]) for b in B]
        res["delta_auc_vs_age_sex"][name] = [float(roc_auc_score(y, preds[name]) - roc_auc_score(y, base)),
                                             float(np.quantile(dd, .025)), float(np.quantile(dd, .975))]
    # Subgroups: discrimination and calibration-in-the-large of age_sex_pagap.
    tek = tek.assign(p=preds["age_sex_pagap"], p0=preds["age_sex"])
    groups = {"sex": tek.RIAGENDR.map({1: "NHANES sex code 1", 2: "NHANES sex code 2"}),
              "age_band": pd.cut(tek.RIDAGEYR, [19, 39, 59, 79], labels=["20-39", "40-59", "60-79"]).astype(str),
              "race_ethnicity": tek.RIDRETH1.map(RACE)}
    res["subgroups"] = {}
    for gname, lab in groups.items():
        res["subgroups"][gname] = {}
        for g, s in tek.groupby(lab):
            yy = s.dead10.values.astype(int)
            ok = 0 < yy.sum() < len(yy)
            res["subgroups"][gname][g] = {"n": int(len(s)), "deaths": int(yy.sum()),
                                          "auc_age_sex": float(roc_auc_score(yy, s.p0)) if ok else None,
                                          "auc_age_sex_pagap": float(roc_auc_score(yy, s.p)) if ok else None,
                                          "observed": float(yy.mean()), "predicted": float(s.p.mean())}
    run.last_test = tek.assign(**{f"pred_{k}": v for k, v in preds.items()})
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "audit_summary.json").write_text(json.dumps(res, indent=1))
    Path(out_dir, "audit_summary.md").write_text(markdown(res))
    return res


def markdown(r: Dict) -> str:
    L = [f"Test set: {r['test']['n_10y']} people with a 10-year outcome ({r['test']['deaths_10y']} deaths); "
         f"C-index on {r['test']['n_cindex']} ({r['test']['deaths_cindex']} deaths).", "",
         "| Model | AUC 10y | AUC 10y (survey-weighted) | C-index | Brier | ECE | Calibration slope |", "|---|---|---|---|---|---|---|"]
    for n, m in r["models"].items():
        L.append(f"| {n} | {m['auc_10y']:.3f} | {m['auc_10y_weighted']:.3f} | {m['c_index']:.3f} | {m['brier']:.4f} | "
                 f"{m['ece']:.4f} | {m['calibration_slope']:.2f} |")
    L += ["", "| Added to age + sex | ΔAUC [95% CI] |", "|---|---|"]
    for n, (d, lo, hi) in r["delta_auc_vs_age_sex"].items():
        L.append(f"| {n} | {d:+.4f} [{lo:+.4f}, {hi:+.4f}] |")
    L += ["", "| Clock | MAE vs age | r with age | mean gap | gap slope on age |", "|---|---|---|---|---|"]
    for n, m in r["clocks"].items():
        L.append(f"| {n} | {m['mae_vs_age']:.2f} | {m['corr_with_age']:.3f} | {m['mean_gap']:+.2f} | {m['gap_slope_on_age']:+.3f} |")
    L += ["", "| Subgroup | n | deaths | AUC age+sex | AUC +PhenoAge gap | observed | predicted |", "|---|---|---|---|---|---|---|"]
    f = lambda v: "n/a" if v is None else f"{v:.3f}"
    for g, items in r["subgroups"].items():
        for k, v in items.items():
            L.append(f"| {g}: {k} | {v['n']} | {v['deaths']} | {f(v['auc_age_sex'])} | {f(v['auc_age_sex_pagap'])} | "
                     f"{v['observed']:.3f} | {v['predicted']:.3f} |")
    return "\n".join(L) + "\n"


def survey_bootstrap(test: pd.DataFrame, models, base: str = "age_sex", n_boot: int = 1000, seed: int = 0) -> Dict:
    """Design-based intervals for the gain in 10-year AUC: resample primary sampling units with replacement within
    each stratum (strata and PSUs are cycle-specific), keep the combined examination weights, and recompute the
    survey-weighted AUC (Rao-Wu style bootstrap, without the rescaling factor)."""
    t = test.copy()
    t["stratum"] = t.CYCLE.astype(str) + ":" + t.SDMVSTRA.astype(int).astype(str)
    t["psu"] = t.stratum + ":" + t.SDMVPSU.astype(int).astype(str)
    y = t.dead10.values.astype(int); w = t.WTMEC_COMB.values
    groups = {h: g.psu.unique() for h, g in t.groupby("stratum")}
    idx_by_psu = {p: np.where(t.psu.values == p)[0] for p in t.psu.unique()}
    r = np.random.default_rng(seed); out = {m: [] for m in models}
    point = {m: roc_auc_score(y, t[f"pred_{m}"], sample_weight=w) - roc_auc_score(y, t[f"pred_{base}"], sample_weight=w)
             for m in models}
    for _ in range(n_boot):
        idx = np.concatenate([idx_by_psu[p] for h, ps in groups.items() for p in r.choice(ps, len(ps))])
        yb, wb = y[idx], w[idx]
        if yb.min() == yb.max():
            continue
        b0 = roc_auc_score(yb, t[f"pred_{base}"].values[idx], sample_weight=wb)
        for m in models:
            out[m].append(roc_auc_score(yb, t[f"pred_{m}"].values[idx], sample_weight=wb) - b0)
    return {m: {"gain_weighted": float(point[m]), "lo": float(np.quantile(v, .025)), "hi": float(np.quantile(v, .975)),
                "n_psu": int(t.psu.nunique()), "n_strata": int(t.stratum.nunique())} for m, v in out.items()}
