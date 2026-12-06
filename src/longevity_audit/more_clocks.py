"""Two more published biological-age methods, next to PhenoAge, on the same nine biomarkers and population.

  KDM  Klemera-Doubal method (Klemera and Doubal, 2006; as implemented by Levine, 2013 and in the BioAge package,
       Kwon and Belsky, 2021): each biomarker is regressed on age; biological age is the age that best explains
       the person's biomarker values, combined with chronological age through the characteristic variance s_BA.
  HD   Homeostatic dysregulation (Cohen et al., 2013): the log Mahalanobis distance of a person's biomarkers from a
       young reference group (here: training-part adults aged 20-30; the BioAge package also excludes people with
       out-of-range clinical values, which this simpler version does not).

Both are fitted on the training part of each split only. Each is then tested as in the main audit: does its gap
(residualised on age) add to age + sex for 10-year death?"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .audit import c_index, prepare
from .clocks import phenotypic_age, ridge_features


class KDM:
    def fit(self, X: np.ndarray, age: np.ndarray):
        A = np.c_[np.ones(len(age)), age]
        coef = np.linalg.lstsq(A, X, rcond=None)[0]                  # rows: intercept q, slope k
        self.q, self.k = coef
        res = X - A @ coef
        self.s = res.std(0, ddof=2)
        r = np.array([np.corrcoef(age, X[:, j])[0, 1] for j in range(X.shape[1])])
        rc = np.sum(r ** 2 / np.sqrt(1 - r ** 2)) / np.sum(np.abs(r) / np.sqrt(1 - r ** 2))
        ba_e = self._ba_e(X)
        span = age.max() - age.min()
        self.s2_ba = max(np.var(ba_e - age) - (1 - rc ** 2) / rc ** 2 * span ** 2 / (12 * X.shape[1]), 1e-6)
        return self

    def _ba_e(self, X):
        w = self.k / self.s ** 2
        return ((X - self.q) * w).sum(1) / np.sum((self.k / self.s) ** 2)

    def predict(self, X, age):
        w = self.k / self.s ** 2
        return (((X - self.q) * w).sum(1) + age / self.s2_ba) / (np.sum((self.k / self.s) ** 2) + 1 / self.s2_ba)


class HD:
    def fit(self, X_ref: np.ndarray):
        self.mu, self.sd = X_ref.mean(0), X_ref.std(0)
        Z = (X_ref - self.mu) / self.sd
        self.icov = np.linalg.pinv(np.cov(Z, rowvar=False))
        return self

    def predict(self, X):
        Z = (X - self.mu) / self.sd
        return np.log(np.sqrt(np.einsum("ij,jk,ik->i", Z, self.icov, Z)))


def one_split(d: pd.DataFrame, seed: int, keep_preds: bool = False) -> Dict:
    tr, te = train_test_split(d.index.values, test_size=0.3, random_state=seed, stratify=d.dead10.astype(int))
    X = ridge_features(d).values; age = d.RIDAGEYR.values.astype(float)
    itr = d.index.get_indexer(tr); ite = d.index.get_indexer(te)
    clocks = {"phenoage": phenotypic_age(d).values,
              "kdm": KDM().fit(X[itr], age[itr]).predict(X, age)}
    young = itr[(age[itr] >= 20) & (age[itr] <= 30)]
    clocks["hd"] = HD().fit(X[young]).predict(X)
    female = (d.RIAGENDR.values == 2).astype(float); y = d.dead10.values.astype(int)
    base = np.c_[age, female]

    preds = {}

    def fit_score(F, name):
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(F[itr], y[itr])
        p = m.predict_proba(F[ite])[:, 1]; preds[name] = p
        return roc_auc_score(y[ite], p), c_index(d.PERMTH_EXM.values[ite], d.died.values[ite].astype(int), p)

    out = {"age_sex": fit_score(base, "age_sex")}
    for name, ba in clocks.items():
        lr = LinearRegression().fit(age[itr, None], ba[itr])
        gap = ba - lr.predict(age[:, None])
        out[name] = fit_score(np.c_[base, gap], name)
        out[name + "_corr_age"] = float(np.corrcoef(age[ite], ba[ite])[0, 1])
    if keep_preds:
        out["test"] = d.iloc[ite].assign(**{f"pred_{k}": v for k, v in preds.items()})
    return out


def compare(df: pd.DataFrame, out_dir: str, seeds: int = 20) -> Dict:
    d = prepare(df)["all"]
    d = d[d.complete & d.dead10.notna()].reset_index(drop=True)
    rows = [one_split(d, s) for s in range(seeds)]
    res = {"n": int(len(d)), "deaths_10y": int(d.dead10.sum()), "splits": seeds}
    base_auc = np.array([r["age_sex"][0] for r in rows]); base_c = np.array([r["age_sex"][1] for r in rows])
    res["age_sex"] = {"auc": float(base_auc.mean()), "c_index": float(base_c.mean())}
    for k in ("phenoage", "kdm", "hd"):
        auc = np.array([r[k][0] for r in rows]); c = np.array([r[k][1] for r in rows])
        g = auc - base_auc
        res[k] = {"auc": float(auc.mean()), "auc_gain_mean": float(g.mean()), "auc_gain_min": float(g.min()),
                  "auc_gain_max": float(g.max()), "splits_better": int((g > 0).sum()),
                  "c_index": float(c.mean()), "c_gain_mean": float((c - base_c).mean()),
                  "corr_with_age": float(np.mean([r[k + "_corr_age"] for r in rows]))}
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "clock_comparison.json").write_text(json.dumps(res, indent=1))
    L = [f"Adults 20-79 with all nine biomarkers and a 10-year outcome: n = {res['n']}, deaths = {res['deaths_10y']}; "
         f"{seeds} splits (70/30).", "",
         "| Model | AUC | AUC gain over age + sex [smallest, largest] | Splits better | C-index | Clock-age correlation |",
         "|---|---|---|---|---|---|",
         f"| age + sex | {res['age_sex']['auc']:.3f} | | | {res['age_sex']['c_index']:.3f} | |"]
    names = {"phenoage": "+ PhenoAge gap", "kdm": "+ KDM gap", "hd": "+ HD (log distance), age-residualised"}
    for k, n in names.items():
        r = res[k]
        L.append(f"| {n} | {r['auc']:.3f} | {r['auc_gain_mean']:+.3f} [{r['auc_gain_min']:+.3f}, {r['auc_gain_max']:+.3f}] | "
                 f"{r['splits_better']} of {seeds} | {r['c_index']:.3f} | {r['corr_with_age']:.2f} |")
    Path(out_dir, "clock_comparison.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return res


def survey_clocks(df: pd.DataFrame, out_dir: str, n_boot: int = 1000, seed: int = 42) -> Dict:
    """Design-based intervals (PSUs resampled within strata, examination weights) for each clock's AUC gain on one
    split, the same procedure as `cli survey` for PhenoAge."""
    from .audit import survey_bootstrap
    d = prepare(df)["all"]
    d = d[d.complete & d.dead10.notna()].reset_index(drop=True)
    r = one_split(d, seed, keep_preds=True)
    res = survey_bootstrap(r["test"], ["phenoage", "kdm", "hd"], n_boot=n_boot)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "survey_clock_gains.json").write_text(json.dumps(res, indent=1))
    v0 = next(iter(res.values()))
    L = [f"Design-based bootstrap: {n_boot} replicates, PSUs resampled within strata ({v0['n_strata']} strata, "
         f"{v0['n_psu']} PSUs); split seed {seed}.", "",
         "| Gap added to age + sex | Survey-weighted gain in AUC [95% design-based interval] |", "|---|---|"]
    L += [f"| {k} | {v['gain_weighted']:+.4f} [{v['lo']:+.4f}, {v['hi']:+.4f}] |" for k, v in res.items()]
    Path(out_dir, "survey_clock_gains.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
    return res
