Test set: 5940 people with a 10-year outcome (689 deaths); C-index on 6637 (1122 deaths).

| Model | AUC 10y | AUC 10y (survey-weighted) | C-index | Brier | ECE | Calibration slope |
|---|---|---|---|---|---|---|
| age | 0.829 | 0.820 | 0.817 | 0.0846 | 0.0084 | 0.99 |
| age_sex | 0.835 | 0.825 | 0.822 | 0.0837 | 0.0092 | 0.99 |
| phenoage | 0.861 | 0.850 | 0.843 | 0.0777 | 0.0102 | 0.99 |
| age_sex_pagap | 0.861 | 0.849 | 0.843 | 0.0773 | 0.0084 | 0.99 |
| age_sex_rgap | 0.856 | 0.846 | 0.840 | 0.0787 | 0.0090 | 0.98 |
| age_sex_bgap | 0.844 | 0.838 | 0.828 | 0.0823 | 0.0112 | 0.99 |
| age_sex_bio | 0.866 | 0.855 | 0.848 | 0.0756 | 0.0083 | 0.98 |

| Added to age + sex | ΔAUC [95% CI] |
|---|---|
| phenoage | +0.0261 [+0.0181, +0.0337] |
| age_sex_pagap | +0.0261 [+0.0191, +0.0326] |
| age_sex_rgap | +0.0217 [+0.0150, +0.0282] |
| age_sex_bgap | +0.0088 [+0.0028, +0.0149] |
| age_sex_bio | +0.0309 [+0.0226, +0.0387] |

| Clock | MAE vs age | r with age | mean gap | gap slope on age |
|---|---|---|---|---|
| phenoage | 6.94 | 0.910 | -3.74 | +0.044 |
| ridgeage | 12.68 | 0.431 | -0.26 | -0.825 |
| boostage | 10.99 | 0.592 | -0.30 | -0.648 |

| Subgroup | n | deaths | AUC age+sex | AUC +PhenoAge gap | observed | predicted |
|---|---|---|---|---|---|---|
| sex: NHANES sex code 1 | 2901 | 416 | 0.822 | 0.850 | 0.143 | 0.136 |
| sex: NHANES sex code 2 | 3039 | 273 | 0.841 | 0.866 | 0.090 | 0.083 |
| age_band: 20-39 | 2154 | 30 | 0.597 | 0.699 | 0.014 | 0.011 |
| age_band: 40-59 | 1988 | 135 | 0.659 | 0.737 | 0.068 | 0.064 |
| age_band: 60-79 | 1798 | 524 | 0.670 | 0.738 | 0.291 | 0.275 |
| race_ethnicity: Mexican American | 1207 | 111 | 0.852 | 0.870 | 0.092 | 0.094 |
| race_ethnicity: Non-Hispanic Black | 1192 | 149 | 0.810 | 0.847 | 0.125 | 0.118 |
| race_ethnicity: Non-Hispanic White | 2879 | 356 | 0.838 | 0.864 | 0.124 | 0.115 |
| race_ethnicity: Other | 228 | 24 | 0.810 | 0.800 | 0.105 | 0.085 |
| race_ethnicity: Other Hispanic | 434 | 49 | 0.853 | 0.875 | 0.113 | 0.095 |
