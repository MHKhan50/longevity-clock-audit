"""Levine Phenotypic Age (Levine et al., 2018, Aging 10:573) and a chronological-age Ridge clock.

Published equation, with albumin g/L, creatinine umol/L, glucose mmol/L, CRP mg/dL (natural log), lymphocyte %,
MCV fL, RDW %, ALP U/L, WBC 1000 cells/uL, age years:
  xb = -19.907 - 0.0336 alb + 0.0095 creat + 0.1953 gluc + 0.0954 ln(CRP) - 0.0120 lymph + 0.0268 MCV
       + 0.3306 RDW + 0.00188 ALP + 0.0554 WBC + 0.0804 age
  mortality score M = 1 - exp(-exp(xb) * (exp(120 g) - 1) / g),  g = 0.0076927
  PhenoAge = 141.50 + ln(-0.00553 ln(1 - M)) / 0.09165
NHANES 1999-2010 report CRP as LBXCRP in mg/dL; 2015-2018 report hs-CRP as LBXHSCRP in mg/L."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["LBXSAL", "LBXSCR", "LBXSGL", "LBXCRP", "LBXLYPCT", "LBXMCVSI", "LBXRDW", "LBXSAPSI", "LBXWBCSI"]
GAMMA = 0.0076927


def phenotypic_age(df: pd.DataFrame, crp_col: str = "LBXCRP", crp_unit: str = "mg/dL") -> pd.Series:
    num = lambda c: pd.to_numeric(df[c], errors="coerce")
    crp = num(crp_col) / (10.0 if crp_unit == "mg/L" else 1.0)
    valid = crp > 0          # the log needs a positive CRP; never imputed silently
    xb = (-19.907 - 0.0336 * num("LBXSAL") * 10 + 0.0095 * num("LBXSCR") * 88.4 + 0.1953 * num("LBXSGL") * 0.0555
          + 0.0954 * np.log(crp.where(valid)) - 0.0120 * num("LBXLYPCT") + 0.0268 * num("LBXMCVSI")
          + 0.3306 * num("LBXRDW") + 0.00188 * num("LBXSAPSI") + 0.0554 * num("LBXWBCSI") + 0.0804 * num("RIDAGEYR"))
    m = 1 - np.exp(-np.exp(xb) * (np.exp(120 * GAMMA) - 1) / GAMMA)
    m = m.clip(1e-12, 1 - 1e-12)
    return (141.50 + np.log(-0.00553 * np.log(1 - m)) / 0.09165).where(valid)


def make_ridge() -> Pipeline:
    """Predicts chronological age from the nine biomarkers (log CRP). Imputation and scaling fit on training rows."""
    return Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)),
                     ("scale", StandardScaler()), ("ridge", Ridge(alpha=10.0))])


def ridge_features(df: pd.DataFrame) -> pd.DataFrame:
    X = df[FEATURES].apply(pd.to_numeric, errors="coerce").copy()
    X["LBXCRP"] = np.log(X["LBXCRP"].clip(lower=0.01))
    return X
