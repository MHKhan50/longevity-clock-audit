"""Additional analyses for the revised paper.

1. Age-clock sweep. Seven clocks trained to predict chronological age from the same nine biomarkers (ridge, elastic
   net, random forest, a small neural network and gradient-boosted trees of three depths), each fitted on the training
   part of 20 stratified 70/30 splits. For each we record its age accuracy on the test part (MAE, correlation) and the
   AUC its age-residualised gap adds to age + sex for 10-year death. This tests whether "more age-accurate clocks add
   less" holds beyond the two clocks of the main analysis.
2. A 95% interval for the adjusted odds ratio of death for an incomplete blood panel (person bootstrap).
3. 95% intervals for the subgroup AUC gains of the headline split (bootstrap within each subgroup)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import ElasticNetCV, LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import mean_absolute_error, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .audit import prepare, run
from .clocks import ridge_features


def age_clocks(seed: int) -> Dict:
    def pipe(m):
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), m)
    hgb = dict(max_iter=300, learning_rate=0.05, random_state=seed)
    return {
        "ridge": pipe(Ridge(alpha=10.0)),
        "elastic_net": pipe(ElasticNetCV(l1_ratio=[0.1, 0.5, 0.9], cv=3, random_state=seed)),
        "random_forest": pipe(RandomForestRegressor(n_estimators=300, min_samples_leaf=20, n_jobs=-1, random_state=seed)),
        "mlp": pipe(MLPRegressor(hidden_layer_sizes=(64, 32), alpha=1e-3, early_stopping=True, max_iter=500,
                                 random_state=seed)),
        "boosted_depth2": HistGradientBoostingRegressor(max_depth=2, **hgb),
        "boosted_default": HistGradientBoostingRegressor(**hgb),
        "boosted_deep": HistGradientBoostingRegressor(max_leaf_nodes=63, min_samples_leaf=10, **hgb),
    }


def _logit_auc(F, y, itr, ite):
    m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(F[itr], y[itr])
    return roc_auc_score(y[ite], m.predict_proba(F[ite])[:, 1])


def clock_sweep(d: pd.DataFrame, seeds: int = 20) -> pd.DataFrame:
    X = ridge_features(d).values
    age = d.RIDAGEYR.values.astype(float); y = d.dead10.values.astype(int)
    base = np.c_[age, (d.RIAGENDR.values == 2).astype(float)]
    rows = []
    for s in range(seeds):
        tr, te = train_test_split(np.arange(len(d)), test_size=0.3, random_state=s, stratify=y)
        auc0 = _logit_auc(base, y, tr, te)
        for name, m in age_clocks(s).items():
            ba = m.fit(X[tr], age[tr]).predict(X)
            gap = ba - LinearRegression().fit(age[tr, None], ba[tr]).predict(age[:, None])
            auc = _logit_auc(np.c_[base, gap], y, tr, te)
            rows.append({"seed": s, "clock": name, "mae": mean_absolute_error(age[te], ba[te]),
                         "corr": float(np.corrcoef(age[te], ba[te])[0, 1]), "auc_gain": auc - auc0})
        print(f"seed {s}: " + ", ".join(f"{r['clock']} {r['mae']:.1f}y {r['auc_gain']:+.3f}"
                                        for r in rows if r["seed"] == s), flush=True)
    return pd.DataFrame(rows)


def odds_ratio_ci(d: pd.DataFrame, n_boot: int = 1000, seed: int = 0) -> Dict:
    k = d[d.dead10.notna()]
    F = np.c_[k.RIDAGEYR / 10, (k.RIAGENDR == 2).astype(float), (~k.complete).astype(float)]
    y = k.dead10.values.astype(int)
    fit = lambda i: float(np.exp(LogisticRegression(penalty=None, max_iter=5000).fit(F[i], y[i]).coef_[0][2]))
    r = np.random.default_rng(seed)
    boots = [fit(r.integers(0, len(y), len(y))) for _ in range(n_boot)]
    return {"odds_ratio": fit(np.arange(len(y))), "lo": float(np.quantile(boots, .025)),
            "hi": float(np.quantile(boots, .975)), "n": int(len(y)), "incomplete": int(F[:, 2].sum()), "n_boot": n_boot}


def subgroup_ci(df: pd.DataFrame, n_boot: int = 1000, seed: int = 0) -> Dict:
    run(df, "/tmp/longevity_headline", seed=42, n_boot=50)
    t = run.last_test
    groups = {"sex": t.RIAGENDR.map({1: "men", 2: "women"}),
              "age_band": pd.cut(t.RIDAGEYR, [19, 39, 59, 79], labels=["20-39", "40-59", "60-79"]).astype(str)}
    r = np.random.default_rng(seed); out = {}
    for gname, lab in groups.items():
        for g, s in t.groupby(lab):
            y = s.dead10.values.astype(int); p1 = s.pred_age_sex_pagap.values; p0 = s.pred_age_sex.values
            gain = roc_auc_score(y, p1) - roc_auc_score(y, p0); bs = []
            for _ in range(n_boot):
                i = r.integers(0, len(y), len(y))
                if 0 < y[i].sum() < len(i):
                    bs.append(roc_auc_score(y[i], p1[i]) - roc_auc_score(y[i], p0[i]))
            out[f"{gname}:{g}"] = {"n": int(len(y)), "deaths": int(y.sum()), "gain": float(gain),
                                   "lo": float(np.quantile(bs, .025)), "hi": float(np.quantile(bs, .975))}
    return out


def revision(df: pd.DataFrame, out_dir: str, seeds: int = 20, n_boot: int = 1000) -> Dict:
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    P = prepare(df)["all"]
    res = {"odds_ratio_incomplete": odds_ratio_ci(P, n_boot)}
    print("odds ratio", res["odds_ratio_incomplete"], flush=True)
    res["subgroups_headline"] = subgroup_ci(df, n_boot)
    print("subgroups", json.dumps(res["subgroups_headline"]), flush=True)
    d = P[P.complete & P.dead10.notna()].reset_index(drop=True)
    sweep = clock_sweep(d, seeds); sweep.to_csv(Path(out_dir, "age_clock_sweep_per_seed.csv"), index=False)
    g = sweep.groupby("clock")
    res["age_clocks"] = {c: {"mae": float(x.mae.mean()), "corr": float(x["corr"].mean()),
                             "auc_gain": float(x.auc_gain.mean()), "auc_gain_lo": float(x.auc_gain.quantile(.025)),
                             "auc_gain_hi": float(x.auc_gain.quantile(.975)), "splits_better": int((x.auc_gain > 0).sum())}
                         for c, x in g}
    a = pd.DataFrame(res["age_clocks"]).T
    from scipy.stats import spearmanr
    rho, pv = spearmanr(a.mae, a.auc_gain)
    res["spearman_mae_vs_gain"] = {"rho": float(rho), "p": float(pv), "n_clocks": int(len(a))}
    Path(out_dir, "revision.json").write_text(json.dumps(res, indent=1))
    L = ["| Age clock | MAE (years) | Correlation with age | AUC gain [2.5-97.5%] | Splits better |", "|---|---|---|---|---|"]
    for c, r in sorted(res["age_clocks"].items(), key=lambda kv: kv[1]["mae"]):
        L.append(f"| {c} | {r['mae']:.2f} | {r['corr']:.2f} | {r['auc_gain']:+.4f} [{r['auc_gain_lo']:+.4f}, "
                 f"{r['auc_gain_hi']:+.4f}] | {r['splits_better']} of {seeds} |")
    L.append(f"\nSpearman correlation of MAE with gain: {rho:+.2f} (p = {pv:.3f}, {len(a)} clocks).")
    o = res["odds_ratio_incomplete"]
    L.append(f"\nIncomplete panel, adjusted odds ratio for 10-year death: {o['odds_ratio']:.2f} [{o['lo']:.2f}, {o['hi']:.2f}]")
    L.append("\n| Subgroup (headline split) | n | Deaths | AUC gain [95% bootstrap] |\n|---|---|---|---|")
    for k, v in res["subgroups_headline"].items():
        L.append(f"| {k} | {v['n']} | {v['deaths']} | {v['gain']:+.3f} [{v['lo']:+.3f}, {v['hi']:+.3f}] |")
    Path(out_dir, "revision.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
    return res
