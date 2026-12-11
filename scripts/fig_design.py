"""Figure 1: participant flow and study design."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from flow_fig import draw

draw(main=[("NHANES 1999-2010 participants\nn = 62,160\nsix survey cycles, linked to the NCHS\nmortality file (follow-up to 2019)", 0.135),
           ("Adults aged 20-79, eligible for linkage\nn = 29,679", 0.085),
           ("Complete nine-biomarker panel\nn = 26,425 (4,448 deaths by 2019)", 0.085),
           ("Random 70/30 train/test splits\nheadline split (seed 42) and 20 repeats;\nclocks, age residualisation and mortality\nmodels fitted on the training part only", 0.135)],
     exclusions={0: ("Excluded, n = 32,481\naged under 20: 29,696\naged 80 or over: 2,739\n(age top-coded differently by cycle)\nnot eligible for linkage: 46", 0.15),
                 1: ("Excluded, n = 3,254\nincomplete biomarker panel\n(their risk of death is\nanalysed in Section 4.5)", 0.12)},
     final=[("Main audit (test part)\n10-year death: AUC, Brier,\ncalibration; all deaths: C-index;\nsubgroups, survey-design\nbootstrap, fasting 8 h or more", 0.17),
            ("Clock comparisons\npeople with a 10-year outcome\nn = 24,105 (2,644 deaths);\nPhenoAge, KDM, HD and seven\nage clocks, 20 stratified splits", 0.17)],
     path="paper/fig_design.pdf")
