import numpy as np
import pandas as pd

from longevity_audit.audit import c_index, ece, run
from longevity_audit.clocks import FEATURES, phenotypic_age
from longevity_audit.data import read_mortality

BASE = dict(LBXSAL=4.2, LBXSCR=0.9, LBXSGL=95.0, LBXCRP=0.2, LBXLYPCT=30.0, LBXMCVSI=90.0, LBXRDW=13.0,
            LBXSAPSI=70.0, LBXWBCSI=7.0)


def test_phenoage_reference_values():
    d = pd.DataFrame([{**BASE, "RIDAGEYR": a} for a in (30, 50, 70)])
    pa = phenotypic_age(d).values
    # Hand calculation of the published equation for this profile (constant 0.09165, not 0.090165).
    assert np.allclose(pa, [28.9, 46.5, 64.0], atol=0.1)


def test_crp_units_agree():
    a = pd.DataFrame([{**BASE, "RIDAGEYR": 50}])
    b = a.drop(columns="LBXCRP").assign(LBXHSCRP=2.0)
    assert np.isclose(phenotypic_age(a).iloc[0], phenotypic_age(b, "LBXHSCRP", "mg/L").iloc[0])


def test_worse_biomarkers_older_and_bad_crp_is_missing():
    d = pd.DataFrame([{**BASE, "RIDAGEYR": 50}, {**BASE, "RIDAGEYR": 50, "LBXRDW": 16.0, "LBXSAL": 3.5},
                      {**BASE, "RIDAGEYR": 50, "LBXCRP": 0.0}])
    pa = phenotypic_age(d)
    assert pa.iloc[1] > pa.iloc[0] + 5 and np.isnan(pa.iloc[2])


def test_mortality_fixed_width(tmp_path):
    line = "000123" + " " * 8 + "1" + "1" + "001" + "1" + "0" + " " * 21 + "100" + "098"
    (tmp_path / "m.dat").write_text(line + "\n")
    m = read_mortality(tmp_path / "m.dat").iloc[0]
    assert (m.SEQN, m.ELIGSTAT, m.MORTSTAT, m.UCOD_LEADING, m.PERMTH_INT, m.PERMTH_EXM) == (123, 1, 1, 1, 100, 98)


def test_c_index_and_ece():
    assert c_index([1, 2, 3], [1, 1, 0], [3, 2, 1]) == 1.0
    assert c_index([1, 2, 3], [1, 1, 0], [1, 2, 3]) == 0.0
    assert ece(np.array([0, 1] * 50), np.full(100, 0.5)) < 1e-9


def test_end_to_end_on_a_synthetic_cohort(tmp_path):
    r = np.random.default_rng(0); n = 3000
    age = r.uniform(20, 80, n); rdw = r.normal(13, 1, n)
    hazard = np.exp(-9 + 0.08 * age + 0.6 * (rdw - 13))
    t = np.minimum(r.exponential(1 / hazard) * 12, 200)
    df = pd.DataFrame({**{k: np.full(n, v) * r.normal(1, 0.05, n) for k, v in BASE.items()},
                       "LBXRDW": rdw, "RIDAGEYR": age.round(), "RIAGENDR": r.integers(1, 3, n), "RIDRETH1": r.integers(1, 6, n),
                       "ELIGSTAT": 1, "MORTSTAT": (t < 200).astype(int), "PERMTH_EXM": np.ceil(t), "WTMEC_COMB": 1.0})
    res = run(df, str(tmp_path), n_boot=50)
    m = res["models"]
    assert m["age_sex_bio"]["auc_10y"] > m["age_sex"]["auc_10y"]
    assert res["delta_auc_vs_age_sex"]["age_sex_pagap"][0] > 0
    assert (tmp_path / "audit_summary.md").exists()


def test_2001_variable_names_are_harmonised():
    from longevity_audit.data import RENAME
    assert RENAME == {"LBDSCR": "LBXSCR", "LBDSAPSI": "LBXSAPSI"}


def test_survey_bootstrap_runs():
    from longevity_audit.audit import survey_bootstrap
    r = np.random.default_rng(1); n = 600
    t = pd.DataFrame({"CYCLE": 1999, "SDMVSTRA": r.integers(1, 4, n), "SDMVPSU": r.integers(1, 3, n),
                      "dead10": r.integers(0, 2, n), "WTMEC_COMB": r.uniform(1, 3, n)})
    t["pred_age_sex"] = r.random(n); t["pred_x"] = t.dead10 * 0.5 + r.random(n) * 0.5
    res = survey_bootstrap(t, ["x"], n_boot=50)["x"]
    assert res["lo"] < res["gain_weighted"] < res["hi"] and res["n_strata"] == 3 and res["gain_weighted"] > 0


def test_revision_runs_on_a_synthetic_cohort(tmp_path):
    from longevity_audit.revision import revision
    r = np.random.default_rng(1); n = 2500
    age = r.uniform(20, 80, n); rdw = r.normal(13, 1, n) + 0.02 * (age - 50)
    hazard = np.exp(-9 + 0.08 * age + 0.6 * (rdw - 13))
    t = np.minimum(r.exponential(1 / hazard) * 12, 200)
    df = pd.DataFrame({**{k: np.full(n, v) * r.normal(1, 0.05, n) for k, v in BASE.items()},
                       "LBXRDW": rdw, "RIDAGEYR": age.round(), "RIAGENDR": r.integers(1, 3, n), "RIDRETH1": r.integers(1, 6, n),
                       "ELIGSTAT": 1, "MORTSTAT": (t < 200).astype(int), "PERMTH_EXM": np.ceil(t), "WTMEC_COMB": 1.0})
    df.loc[r.random(n) < 0.1, "LBXSAL"] = np.nan
    res = revision(df, str(tmp_path), seeds=2, n_boot=20)
    assert len(res["age_clocks"]) == 7
    o = res["odds_ratio_incomplete"]
    assert o["lo"] <= o["odds_ratio"] <= o["hi"]
    assert (tmp_path / "revision.md").exists()
