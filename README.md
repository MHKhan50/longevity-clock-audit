# Longevity Clock Audit

**Does a "biological age" computed from routine blood tests tell us more about who will die in the next ten years than
chronological age already does? Or does it mostly re-encode age, missing data and population differences?**

Version `0.2.0` · Python 3.9+ · numpy, pandas, scikit-learn · runs on a laptop in a few minutes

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
To be filled after the run on the full data (`results/audit_summary.md`).

## Run
```bash
bash scripts/run_mac.sh
```

## Limits
- Not a clinical tool. It does not estimate any individual's "true" biological age.
- Survey weights are used for weighted AUC only; model fitting and intervals do not use the full design (strata, PSU).
- Serum creatinine was not recalibrated across cycles (NHANES publishes adjustment equations for some cycles).
- Ages 80 and over are top-coded differently across cycles and are excluded.
- The public-use mortality files are perturbed for some variables to protect confidentiality (not vital status or
  follow-up time for most records); see the NCHS documentation.

## Related work
- Levine et al. (2018). An epigenetic biomarker of aging for lifespan and healthspan. Aging 10(4):573-591.
- Liu et al. (2018). A new aging measure captures morbidity and mortality risk across diverse subpopulations from
  NHANES IV: a cohort study. PLoS Medicine.
- Moqri et al. (2023). Biomarkers of aging for the identification and evaluation of longevity interventions. Cell.

## Licence and citation
Code: MIT. See `CITATION.cff`. NHANES and the Linked Mortality Files are public-use data from CDC/NCHS; cite them as
NCHS asks.
