"""Figure 1: study design."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from design_fig import draw

draw([
    ("Data", ["NHANES 1999-2010", "6 cycles, ages 20-79", "Linked Mortality File", "follow-up to 2019",
              "", "29,679 eligible", "26,425 complete", "5,270 deaths"], "blue"),
    ("Split", ["70% train / 30% test", "stratified by outcome", "", "headline: seed 42",
               "repeats: 20 seeds", "", "all fitting on", "train only"], "yellow"),
    ("Clocks", ["Phenotypic Age", "(published equation)", "ridge age clock", "boosted age clock",
                "KDM", "HD", "", "gap = clock residual", "on age"], "green"),
    ("Mortality models", ["logistic, 10-year death", "", "age + sex", "+ clock gap",
                          "PhenoAge + sex", "+ nine biomarkers", "(upper reference)"], "blue"),
    ("Evaluation (test)", ["AUC, C-index, Brier", "calibration", "gain vs age + sex", "",
                           "subgroups", "survey bootstrap", "fasting ≥ 8 h", "missing panels"], "red"),
], "paper/fig_design.pdf")
