| Age clock | MAE (years) | Correlation with age | AUC gain [2.5-97.5%] | Splits better |
|---|---|---|---|---|
| boosted_default | 10.99 | 0.60 | +0.0107 [+0.0052, +0.0152] | 20 of 20 |
| boosted_deep | 11.00 | 0.59 | +0.0099 [+0.0032, +0.0149] | 20 of 20 |
| mlp | 11.02 | 0.59 | +0.0112 [+0.0067, +0.0170] | 20 of 20 |
| random_forest | 11.22 | 0.58 | +0.0110 [+0.0043, +0.0163] | 20 of 20 |
| boosted_depth2 | 11.24 | 0.58 | +0.0111 [+0.0068, +0.0154] | 20 of 20 |
| ridge | 12.76 | 0.42 | +0.0212 [+0.0170, +0.0261] | 20 of 20 |
| elastic_net | 12.77 | 0.42 | +0.0213 [+0.0170, +0.0262] | 20 of 20 |

Spearman correlation of MAE with gain: +0.86 (p = 0.014, 7 clocks).

Incomplete panel, adjusted odds ratio for 10-year death: 2.20 [1.90, 2.54]

| Subgroup (headline split) | n | Deaths | AUC gain [95% bootstrap] |
|---|---|---|---|
| sex:men | 3462 | 482 | +0.032 [+0.024, +0.040] |
| sex:women | 3798 | 299 | +0.033 [+0.022, +0.044] |
| age_band:20-39 | 2721 | 34 | +0.063 [+0.004, +0.121] |
| age_band:40-59 | 2399 | 159 | +0.101 [+0.067, +0.138] |
| age_band:60-79 | 2140 | 588 | +0.084 [+0.065, +0.106] |
