"""Figure 1 of the paper: gain in 10-year AUC over age + sex in each of the 20 splits."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ps = pd.read_csv("results/repeated_splits/per_seed.csv")
rows = [("Boosted age clock gap\n(MAE 11.0 y)", "auc_age_sex_bgap", "#E3A800"),
        ("Ridge age clock gap\n(MAE 12.7 y)", "auc_age_sex_rgap", "#5FA65A"),
        ("Phenotypic Age gap\n(MAE 6.9 y)", "auc_age_sex_pagap", "#1F4E9C"),
        ("Nine biomarkers\nfitted for death", "auc_age_sex_bio", "#C8102E")]
fig, ax = plt.subplots(figsize=(6.4, 3.0))
rng = np.random.default_rng(0)
for i, (lab, col, c) in enumerate(rows):
    g = ps[col] - ps["auc_age_sex"]
    ax.scatter(g, i + rng.uniform(-0.12, 0.12, len(g)), s=14, color=c, alpha=0.75, edgecolor="white", linewidth=0.4)
    ax.plot([g.quantile(.025), g.quantile(.975)], [i, i], color=c, lw=1.5)
    ax.plot(g.mean(), i, marker="|", color="black", ms=14, mew=1.6)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=8)
ax.axvline(0, color="#999", lw=0.8)
ax.set_xlabel("Gain in 10-year AUC over age + sex (each dot: one of 20 splits)", fontsize=8.5)
ax.tick_params(axis="x", labelsize=8)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig("paper/fig_gains.pdf"); print("ok")
