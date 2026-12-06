Test set: 7260 people with a 10-year outcome (781 deaths); C-index on 7928 (1332 deaths).

| Model | AUC 10y | AUC 10y (survey-weighted) | C-index | Brier | ECE | Calibration slope |
|---|---|---|---|---|---|---|
| age | 0.831 | 0.825 | 0.818 | 0.0799 | 0.0080 | 1.01 |
| age_sex | 0.838 | 0.830 | 0.824 | 0.0787 | 0.0059 | 1.02 |
| phenoage | 0.869 | 0.863 | 0.847 | 0.0713 | 0.0113 | 1.05 |
| age_sex_pagap | 0.869 | 0.861 | 0.848 | 0.0712 | 0.0128 | 1.05 |
| age_sex_rgap | 0.859 | 0.849 | 0.841 | 0.0733 | 0.0133 | 1.04 |
| age_sex_bgap | 0.851 | 0.845 | 0.832 | 0.0761 | 0.0085 | 1.06 |
| age_sex_bio | 0.874 | 0.867 | 0.852 | 0.0696 | 0.0144 | 1.04 |

| Added to age + sex | ΔAUC [95% CI] |
|---|---|
| phenoage | +0.0318 [+0.0244, +0.0393] |
| age_sex_pagap | +0.0310 [+0.0243, +0.0373] |
| age_sex_rgap | +0.0219 [+0.0151, +0.0280] |
| age_sex_bgap | +0.0135 [+0.0079, +0.0184] |
| age_sex_bio | +0.0361 [+0.0281, +0.0433] |

| Clock | MAE vs age | r with age | mean gap | gap slope on age |
|---|---|---|---|---|
| phenoage | 6.94 | 0.909 | -3.63 | +0.053 |
| ridgeage | 12.73 | 0.439 | -0.14 | -0.821 |
| boostage | 11.00 | 0.601 | -0.20 | -0.650 |

| Subgroup | n | deaths | AUC age+sex | AUC +PhenoAge gap | observed | predicted |
|---|---|---|---|---|---|---|
| sex: NHANES sex code 1 | 3462 | 482 | 0.829 | 0.860 | 0.139 | 0.142 |
| sex: NHANES sex code 2 | 3798 | 299 | 0.835 | 0.869 | 0.079 | 0.086 |
| age_band: 20-39 | 2721 | 34 | 0.675 | 0.738 | 0.012 | 0.012 |
| age_band: 40-59 | 2399 | 159 | 0.647 | 0.748 | 0.066 | 0.071 |
| age_band: 60-79 | 2140 | 588 | 0.679 | 0.763 | 0.275 | 0.287 |
| race_ethnicity: Mexican American | 1516 | 143 | 0.857 | 0.876 | 0.094 | 0.099 |
| race_ethnicity: Non-Hispanic Black | 1423 | 173 | 0.837 | 0.870 | 0.122 | 0.125 |
| race_ethnicity: Non-Hispanic White | 3558 | 405 | 0.829 | 0.864 | 0.114 | 0.119 |
| race_ethnicity: Other | 268 | 25 | 0.841 | 0.848 | 0.093 | 0.085 |
| race_ethnicity: Other Hispanic | 495 | 35 | 0.853 | 0.869 | 0.071 | 0.088 |
