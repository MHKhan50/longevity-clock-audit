# Longevity Clock Audit

[![tests](https://github.com/MHKhan50/longevity-clock-audit/actions/workflows/tests.yml/badge.svg)](https://github.com/MHKhan50/longevity-clock-audit/actions/workflows/tests.yml)

**Does a "biological age" computed from routine blood tests tell us more about who will die in the next ten years than
chronological age already does? Or does it mostly re-encode age, missing data and population differences?**

Version `0.3.1` · Python 3.9+ · numpy, pandas, scikit-learn · runs on a laptop in a few minutes

Biological-age clocks are often judged by how well they predict chronological age. That is the wrong test: a perfect age
predictor adds nothing beyond a birth date. This audit asks the useful question, whether the clock adds information
about mortality, and checks the clock for three common problems: an age gap that depends on age (regression to the
mean), missing biomarkers that are not missing at random, and uneven performance across sex, age and ethnic groups.

## Data
- **NHANES 1999-2010**, six cycles (CDC/NCHS, public use): demographics, standard biochemistry, complete blood count
  and C-reactive protein.
- **NCHS public-use Linked Mortality Files**, follow-up to 31 December 2019 (9 to 20 years after the examination).

Both are downloaded from CDC by `scripts/run_mac.sh`; SHA-256 hashes go to `results/download_manifest.csv`. No data
are committed. NHANES 2017-2018 is not used for the mortality question because its follow-up ends about two years
after the examination.

## Clocks
1. **Phenotypic Age** (Levine et al., 2018): the published equation from albumin, creatinine, glucose, CRP,
   lymphocyte %, MCV, RDW, alkaline phosphatase, white cell count and age. Derived on NHANES III, so NHANES 1999-2010
   is an independent cohort for it. Units are converted to the published ones (albumin g/L, creatinine µmol/L,
   glucose mmol/L, CRP mg/dL). The final constant is 0.09165.
2. **Ridge age clock:** the nine biomarkers trained to predict chronological age, as many published clocks are.
3. **Boosted-tree age clock:** the same target with gradient-boosted trees, a non-linear clock of the kind often
   reported with higher age accuracy.

## Design
- Adults aged 20-79 at examination, eligible for linkage, with all nine biomarkers; split 70/30 by person.
- Everything that is fitted (Ridge clock, logistic models, the regression of each clock on age) uses the training
  part only.
- Outcome: death within 10 years (people alive with shorter follow-up are left out of this outcome; the C-index uses
  everyone with their full follow-up).
- Models for death: age; age + sex; **Phenotypic Age + sex** (biological age instead of chronological age);
  age + sex + **PhenoAge gap**; age + sex + **Ridge-clock gap**; age + sex + **boosted-clock gap**; age + sex + the nine biomarkers fitted for death
  directly (an upper reference). The gaps are residualised on age so that they cannot carry age back in.
- Metrics: AUC (also with survey weights), Harrell's C-index, Brier score, expected calibration error, calibration
  slope; ΔAUC against age + sex with a bootstrap interval; subgroups by sex, age band and race/ethnicity (NHANES
  RIDRETH1), with observed against predicted 10-year mortality.
- Missingness: share missing per biomarker, the 10-year mortality and age of people with and without a complete
  panel, and the odds ratio for death of an incomplete panel adjusted for age and sex (does missingness itself carry
  risk, so that a model could learn it as a shortcut?).

## Results

![Gain in 10-year death AUC by clock, age accuracy against gain, and gain by age band](figures/clock_gains.png)
NHANES 1999-2010: 29,679 adults aged 20-79 eligible for linkage, 26,425 with all nine biomarkers (4,448 of them
died by 2019; 5,270 of all 29,679 eligible). Test part: 7,260 people with a 10-year outcome (781 deaths); C-index on 7,928 (1,332 deaths).

| Model for 10-year death | AUC | AUC (survey-weighted) | C-index | Brier | ECE | Calibration slope |
|---|---|---|---|---|---|---|
| age | 0.831 | 0.825 | 0.818 | 0.0799 | 0.0080 | 1.01 |
| age + sex | 0.838 | 0.830 | 0.824 | 0.0787 | 0.0059 | 1.02 |
| PhenoAge + sex | 0.869 | 0.863 | 0.847 | 0.0713 | 0.0113 | 1.05 |
| age + sex + PhenoAge gap | 0.869 | 0.861 | 0.848 | 0.0712 | 0.0128 | 1.05 |
| age + sex + Ridge-clock gap | 0.859 | 0.849 | 0.841 | 0.0733 | 0.0133 | 1.04 |
| age + sex + boosted-clock gap | 0.851 | 0.845 | 0.832 | 0.0761 | 0.0085 | 1.06 |
| age + sex + nine biomarkers (fitted for death) | 0.874 | 0.867 | 0.852 | 0.0696 | 0.0144 | 1.04 |

| Added to age + sex | ΔAUC [95% CI] |
|---|---|
| PhenoAge (replacing age) | +0.032 [+0.024, +0.039] |
| PhenoAge gap | +0.031 [+0.024, +0.037] |
| Ridge-clock gap | +0.022 [+0.015, +0.028] |
| Boosted-clock gap | +0.014 [+0.008, +0.018] |
| Nine biomarkers fitted for death | +0.036 [+0.028, +0.043] |

| Clock | Error vs age (MAE, years) | Correlation with age | Mean gap | Slope of gap on age |
|---|---|---|---|---|
| PhenoAge | 6.94 | 0.909 | −3.63 | +0.053 |
| Ridge age clock | 12.73 | 0.439 | −0.14 | −0.821 |
| Boosted age clock | 11.00 | 0.601 | −0.20 | −0.650 |

Subgroups (age + sex → + PhenoAge gap, AUC): men 0.829 → 0.860; women 0.835 → 0.869; ages 20-39 0.675 → 0.738,
40-59 0.647 → 0.748, 60-79 0.679 → 0.763; Mexican American 0.857 → 0.876; non-Hispanic Black 0.837 → 0.870;
non-Hispanic White 0.829 → 0.864; other Hispanic 0.853 → 0.869; other 0.841 → 0.848 (268 people, 25 deaths).
Observed and predicted 10-year mortality agree within 1.7 points in every group. Full table: `results/audit_summary.md`.

Missingness: 11% of adults lack at least one biomarker. Their 10-year mortality is 18.0% against 11.0% for people with
a complete panel, at the same mean age (47.0 against 47.1). Adjusted for age and sex, an incomplete panel has an
**odds ratio of 2.19** for death within 10 years.

**Robustness across 20 splits.** The whole audit was repeated on 20 different 70/30 splits (seeds 1-20;
`results/repeated_splits/`). Gain in 10-year AUC over age + sex, mean [2.5th-97.5th percentile over splits]:

| Added to age + sex | Gain | Splits with a gain |
|---|---|---|
| PhenoAge (replacing age) | +0.028 [+0.023, +0.035] | 20 of 20 |
| PhenoAge gap | +0.028 [+0.023, +0.034] | 20 of 20 |
| Ridge-clock gap | +0.020 [+0.013, +0.028] | 20 of 20 |
| Boosted-clock gap | +0.010 [+0.004, +0.016] | 20 of 20 |
| Nine biomarkers fitted for death | +0.033 [+0.028, +0.040] | 20 of 20 |

The ranking is the same in every one of the 20 splits: the death-fitted reference above PhenoAge, PhenoAge above the
Ridge clock, and the Ridge clock above the more age-accurate boosted clock. The headline split (seed 42) is typical.

**Survey design.** NHANES is a complex survey, so the gains were also estimated with the combined examination weights
and a design-based bootstrap that resamples primary sampling units within strata (89 strata, 180 PSUs, 1,000
replicates; `results/survey_design/`). Survey-weighted gain in 10-year AUC over age + sex [95% design-based interval]:

| Added to age + sex | Gain |
|---|---|
| PhenoAge (replacing age) | +0.033 [+0.025, +0.040] |
| PhenoAge gap | +0.032 [+0.025, +0.038] |
| Ridge-clock gap | +0.019 [+0.012, +0.027] |
| Boosted-clock gap | +0.015 [+0.010, +0.020] |
| Nine biomarkers fitted for death | +0.037 [+0.030, +0.044] |

Accounting for the design does not change any conclusion: every gain stays clearly above zero, PhenoAge stays close to
the death-fitted reference, and both age-trained clocks add less.

**Comparison with the published validation.** Liu et al. (2018) validated Phenotypic Age on the same NHANES
1999-2010 cycles, with mortality follow-up to 2011. They report a 10-year AUC of 0.879 for Phenotypic Age against 0.855
for chronological age (a gain of 0.024). Here, with follow-up to 2019, the values are 0.869 against 0.831 (a gain of
0.038 over age, 0.031 over age + sex). The direction and size agree; the remaining differences have known sources:

| | Liu et al. (2018) | This audit |
|---|---|---|
| Follow-up | to 2011 (about 12.5 years) | to 2019 (9-20 years) |
| Sample | 11,432 adults 20-84, fasting at least 8 hours, survey weights present | 26,425 adults 20-79 with all nine biomarkers, any fasting time |
| Evaluation | whole sample | 30% held-out test set, 20 repeated splits, design-based intervals |
| Ages 80-84 | included | excluded (top-coding differs across cycles) |

The fasting rule matters most: glucose is one of the nine biomarkers, and non-fasting values add noise, which may explain
the slightly lower AUC here. Restricting to people who fasted at least 8 hours, as Liu et al. did (`fasting`
command, 20 splits, `results/fasting_8h/`), confirms it: PhenoAge reaches 0.869 [0.861, 0.877] and its gain over age +
sex rises to +0.034 [+0.025, +0.041], better in 20 of 20 splits. The ordering of the clocks is unchanged (Ridge-clock gap
+0.023, boosted-clock gap +0.011). The published correction to Liu et
al. (PLoS Medicine 16(2): e1002760, 2019) gives the final constant as 0.09165, the value used here; the 0.090165 in the
first version of this project was a transcription error.

### Three biological-age methods on the same splits
Is the gain specific to PhenoAge? This compares two other published methods on the same nine biomarkers, population
and 20 splits. Klemera-Doubal (KDM) is fitted on age alone; homeostatic dysregulation (HD) is the log Mahalanobis
distance from training adults aged 20-30. Both are fitted on the training part of each split, and each gap is
residualised on age (`python -m longevity_audit.cli clocks`; `results/clock_comparison/`). In this table, people with
all nine biomarkers and a 10-year outcome are included: n = 24,105, 2,644 deaths.

| Model | 10-year AUC | Gain over age + sex [smallest, largest] | Splits better | C-index | Correlation with age |
|---|---|---|---|---|---|
| age + sex | 0.833 | | | 0.819 | |
| + PhenoAge gap | 0.862 | **+0.029** [+0.023, +0.033] | 20 of 20 | 0.843 | 0.91 |
| + KDM gap | 0.858 | +0.024 [+0.019, +0.029] | 20 of 20 | 0.840 | 0.94 |
| + HD | 0.859 | +0.026 [+0.022, +0.032] | 20 of 20 | 0.841 | 0.23 |

All three methods add 2.4 to 2.9 AUC points in every split. PhenoAge is best by a small margin, which fits, because it
was derived for mortality. KDM, which never saw a death, comes within 0.005 of it. HD barely tracks age (r = 0.23) yet
adds as much. So the signal is in how far a person's blood values sit from a healthy pattern, not in "age-likeness",
and the main finding does not depend on the choice of clock.

These are design-based intervals for the same three gains, from one split (seed 42). Primary sampling units are
resampled within strata, using the examination weights (1,000 replicates, 89 strata, 180 PSUs;
`python -m longevity_audit.cli survey-clocks`):

| Gap added to age + sex | Survey-weighted AUC gain [95% design-based interval] |
|---|---|
| PhenoAge | +0.025 [+0.019, +0.030] |
| KDM | +0.022 [+0.017, +0.028] |
| HD | +0.022 [+0.016, +0.028] |

All three intervals are well clear of zero and overlap each other. The PhenoAge gap gains less here (+0.025) than in
the main audit's survey table (+0.032). That is expected, because each number comes from a single split and the two
analyses use different train/test splits and sample filters. The finding to rely on is the 20-split comparison above;
these intervals show that the design does not change it.

**What the numbers say**
1. **Biological age adds real information.** Phenotypic Age raises the 10-year AUC by about three points over age and
   sex (0.838 → 0.869), with a confidence interval well away from zero, in both sexes, every age band and every
   ethnic group large enough to test. It gets close to a model fitted for death directly (0.874).
2. **Predicting age well is the wrong target.** The boosted clock predicts age better than the Ridge clock (error 11.0
   against 12.7 years) but carries less information about death (+0.014 against +0.022). PhenoAge was built on
   mortality, not age, and is the most informative. Ranking clocks by age accuracy would rank them in the wrong order.
3. **Raw age gaps mislead.** The gap of the age-trained clocks falls steeply with age (slope −0.82 and −0.65): they call
   older people "young" and younger people "old" by construction. Any claim about a person's biological age gap has to
   be adjusted for chronological age first, as is done here.
4. **Missing blood tests are a risk factor in themselves.** People without a complete panel are about twice as likely
   to die within ten years at the same age. A model that sees missingness can learn it as a shortcut, and an analysis
   that drops these people (as complete-case clocks do) studies a healthier population than the one it describes.
5. **PhenoAge runs young in this cohort.** The mean gap is −3.6 years, so the published equation, derived on NHANES III
   (1988-1994), does not transfer exactly to later cohorts in level, even though its ranking holds.

## Run
```bash
bash scripts/run_mac.sh
```

## Limits
- Not a clinical tool. It does not estimate any individual's "true" biological age.
- Models are fitted without weights; the survey design enters the evaluation (weighted AUC, design-based intervals).
- Serum creatinine was not recalibrated across cycles (NHANES publishes adjustment equations for some cycles).
- 2001-2002 names creatinine and ALP `LBDSCR` and `LBDSAPSI`; the pipeline renames them (without this, a whole cycle
  silently drops out).
- Ages 80 and over are top-coded differently across cycles and are excluded.
- The public-use mortality files are perturbed for some variables to protect confidentiality (not vital status or
  follow-up time for most records); see the NCHS documentation.

## Related work
- Levine et al. (2018). An epigenetic biomarker of aging for lifespan and healthspan. Aging 10(4):573-591.
- Liu et al. (2018). A new aging measure captures morbidity and mortality risk across diverse subpopulations from
  NHANES IV: a cohort study. PLoS Medicine 15(12): e1002718; correction: PLoS Medicine 16(2): e1002760 (2019).
- Klemera, P. and Doubal, S. (2006). A new approach to the concept and computation of biological age. Mech Ageing Dev 127:240-248.
- Cohen, A. A. et al. (2013). A novel statistical approach shows evidence for multi-system physiological dysregulation during aging. Mech Ageing Dev 134:110-117.
- Kwon, D. and Belsky, D. W. (2021). A toolkit for quantifying aging using the BioAge R package. GeroScience 43:2795-2808.
- Moqri et al. (2023). Biomarkers of aging for the identification and evaluation of longevity interventions. Cell.

## Licence and citation
Code: MIT. See `CITATION.cff`. NHANES and the Linked Mortality Files are public-use data from CDC/NCHS; cite them as
NCHS asks.

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).
