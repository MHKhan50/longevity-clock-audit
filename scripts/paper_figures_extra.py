"""Figures 2-6 of the paper, from the result files in results/. Colours: blue, yellow, red, light green."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

B, Y, R, G = "#1F4E9C", "#E3A800", "#C8102E", "#5FA65A"
plt.rcParams.update({"font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False})
A = json.load(open("results/audit_summary.json"))
RS = json.load(open("results/repeated_splits/summary.json"))
F = json.load(open("results/fasting_8h/summary.json"))
C = json.load(open("results/clock_comparison/clock_comparison.json"))
S = json.load(open("results/clock_comparison/survey_clock_gains.json"))

# Fig 2: ranked gains of the seven age clocks and PhenoAge on the same 20 stratified splits, MAE in the labels
RV = json.load(open("results/revision/revision.json"))
names = {"ridge": "Ridge", "elastic_net": "Elastic net", "random_forest": "Random forest", "mlp": "Neural network",
         "boosted_depth2": "Boosted trees, depth 2", "boosted_default": "Boosted trees", "boosted_deep": "Boosted trees, 63 leaves"}
rows = [(f"{n} (MAE {RV['age_clocks'][k]['mae']:.1f} y)", RV["age_clocks"][k]["auc_gain"], RV["age_clocks"][k]["auc_gain_lo"],
         RV["age_clocks"][k]["auc_gain_hi"], G if k in ("ridge", "elastic_net") else Y) for k, n in names.items()]
rows.sort(key=lambda r: r[1])
pa = C["phenoage"]
rows.append((f"PhenoAge (MAE {A['clocks']['phenoage']['mae_vs_age']:.1f} y; age is an input)", pa["auc_gain_mean"],
             pa["auc_gain_min"], pa["auc_gain_max"], B))
fig, ax = plt.subplots(figsize=(6.0, 3.2))
for i, (lab, m, lo, hi, col) in enumerate(rows):
    ax.plot([lo, hi], [i, i], color=col, lw=2.2, solid_capstyle="round")
    ax.plot(m, i, "o", color=col, ms=6, mec="white", mew=0.8)
ax.axhline(len(rows) - 1.5, color="#bbb", lw=0.8, ls=":")
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows])
ax.set_xlabel("Gain in 10-year AUC over age + sex")
ax.set_xlim(0, 0.036); ax.grid(axis="x", color="#e5e5e5")
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([], [], color=G, lw=2.2, label="linear age clock"), Line2D([], [], color=Y, lw=2.2, label="non-linear age clock")],
          frameon=False, loc="lower right", fontsize=8)
fig.tight_layout(); fig.savefig("paper/fig_accuracy_vs_signal.pdf")

# Fig 3: three constructions, repeated splits and survey design
fig, ax = plt.subplots(figsize=(5.2, 2.6))
labels = [("PhenoAge", "phenoage", B), ("KDM", "kdm", G), ("HD", "hd", Y)]
for i, (lab, k, col) in enumerate(labels):
    c = C[k]
    ax.plot([c["auc_gain_min"], c["auc_gain_max"]], [i + 0.12] * 2, color=col, lw=2)
    ax.plot(c["auc_gain_mean"], i + 0.12, "o", color=col, ms=6, label="20 splits: mean, smallest to largest" if i == 0 else None)
    s = S[k]
    ax.plot([s["lo"], s["hi"]], [i - 0.12] * 2, color=col, lw=2, ls=(0, (3, 1.5)))
    ax.plot(s["gain_weighted"], i - 0.12, "s", mfc="white", color=col, ms=6,
            label="survey-weighted, design-based 95% CI" if i == 0 else None)
    ax.text(0.0435, i, f"r with age = {c['corr_with_age']:.2f}", va="center", fontsize=8)
ax.set_yticks(range(3)); ax.set_yticklabels([l[0] for l in labels]); ax.set_xlim(0.01, 0.05)
ax.set_xlabel("Gain in 10-year AUC over age + sex"); ax.legend(frameon=False, fontsize=7.5, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
fig.tight_layout(); fig.savefig("paper/fig_three_clocks.pdf")

# Fig 4: subgroups
sg = A["subgroups"]; rows = []
names = {"NHANES sex code 1": "Men", "NHANES sex code 2": "Women"}
for grp in ("sex", "age_band", "race_ethnicity"):
    for k, v in sg[grp].items():
        rows.append((names.get(k, k), v["auc_age_sex"], v["auc_age_sex_pagap"], v["n"], v["deaths"]))
fig, ax = plt.subplots(figsize=(5.4, 3.6))
for i, (lab, a0, a1, n, d) in enumerate(rows[::-1]):
    ax.annotate("", xy=(a1, i), xytext=(a0, i), arrowprops=dict(arrowstyle="->", color="#777", lw=1))
    ax.plot(a0, i, "o", color=Y, ms=6); ax.plot(a1, i, "o", color=B, ms=6)
    ax.text(0.905, i, f"n = {n:,}, {d} deaths", va="center", fontsize=7.5)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows[::-1]])
ax.set_xlim(0.62, 0.90); ax.set_xlabel("10-year AUC within the subgroup")
ax.plot([], [], "o", color=Y, label="age + sex"); ax.plot([], [], "o", color=B, label="+ PhenoAge gap")
ax.legend(frameon=False, loc="lower left", fontsize=8)
fig.tight_layout(); fig.savefig("paper/fig_subgroups.pdf")

# Fig 5: gap slopes (regression to the mean) and missingness
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.4, 2.7), gridspec_kw={"width_ratios": [1.3, 1]})
age = np.linspace(20, 79, 50); mid = 49.5
for name, ck, col in (("PhenoAge", "phenoage", B), ("Ridge age clock", "ridgeage", G), ("Boosted age clock", "boostage", Y)):
    c = A["clocks"][ck]
    a1.plot(age, c["mean_gap"] + c["gap_slope_on_age"] * (age - mid), color=col, lw=2, label=f"{name} (slope {c['gap_slope_on_age']:+.2f})")
a1.axhline(0, color="#999", lw=0.8); a1.set_xlabel("Chronological age (years)"); a1.set_ylabel("Raw age gap (years)")
a1.legend(frameon=False, fontsize=7); a1.set_title("Fitted linear trend of the raw gap", fontsize=8.5)
m = A["missingness"]
a2.bar([0, 1], [100 * m["10y_mortality_complete"], 100 * m["10y_mortality_incomplete"]], color=[B, R], width=0.6)
for x, v in ((0, m["10y_mortality_complete"]), (1, m["10y_mortality_incomplete"])):
    a2.text(x, 100 * v + 0.4, f"{100 * v:.1f}%", ha="center", fontsize=8)
a2.set_xticks([0, 1]); a2.set_xticklabels(["complete panel", "incomplete panel"]); a2.set_ylabel("10-year mortality (%)")
_o = RV['odds_ratio_incomplete']; a2.set_title(f"Same mean age; adjusted OR {_o['odds_ratio']:.2f} ({_o['lo']:.2f}-{_o['hi']:.2f})", fontsize=8.5); a2.set_ylim(0, 21)
fig.tight_layout(); fig.savefig("paper/fig_gap_and_missing.pdf")

# Fig 6: all participants against fasting at least eight hours
fig, ax = plt.subplots(figsize=(5.2, 2.6))
keys = [("PhenoAge", "phenoage"), ("PhenoAge gap", "age_sex_pagap"), ("Ridge gap", "age_sex_rgap"),
        ("Boosted gap", "age_sex_bgap"), ("Biomarkers fitted", "age_sex_bio")]
x = np.arange(len(keys)); w = 0.36
for off, src, col, lab in ((-w / 2, RS, B, "all participants"), (w / 2, F, G, "fasted at least 8 h")):
    mean = [src[k]["gain_mean"] for _, k in keys]
    err = [[src[k]["gain_mean"] - src[k]["gain_lo"] for _, k in keys], [src[k]["gain_hi"] - src[k]["gain_mean"] for _, k in keys]]
    ax.bar(x + off, mean, w, yerr=err, color=col, capsize=2, label=lab, error_kw={"lw": 0.8})
ax.set_xticks(x); ax.set_xticklabels([k for k, _ in keys], fontsize=7.5)
ax.set_ylabel("Gain in AUC over age + sex"); ax.legend(frameon=False, fontsize=7.5)
fig.tight_layout(); fig.savefig("paper/fig_fasting.pdf")
print("ok")
