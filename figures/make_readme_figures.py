"""Figures for the README, drawn from the numbers reported in the README tables (see the results files named there)."""
import os
import numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
B, Y, R, G, GR = "#1f5fbf", "#f2c12e", "#d62728", "#7cc47c", "#9e9e9e"
def style(ax):
    for a in (ax if hasattr(ax, "__iter__") else [ax]):
        a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", alpha=0.3)


names = ["PhenoAge\n(replacing age)", "PhenoAge gap", "Ridge-clock gap", "Boosted-clock gap", "Nine biomarkers\nfitted for death"]
d = [(0.032, 0.024, 0.039), (0.031, 0.024, 0.037), (0.022, 0.015, 0.028), (0.014, 0.008, 0.018), (0.036, 0.028, 0.043)]
fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
y = np.arange(len(names))[::-1]; c = [B, B, Y, R, G]
for yi, (m, lo, hi), ci in zip(y, d, c):
    ax[0].plot([lo, hi], [yi, yi], color=ci, lw=3); ax[0].plot(m, yi, "o", color=ci, ms=8)
ax[0].set_yticks(y, names, fontsize=8); ax[0].axvline(0, color="black", lw=0.8)
ax[0].set_xlabel("gain in 10-year death AUC over age + sex (95% CI)"); ax[0].set_title("What each clock adds", fontsize=10)
mae = [6.94, 12.73, 11.00]; gain = [0.031, 0.022, 0.014]; lab = ["PhenoAge", "Ridge clock", "Boosted clock"]
for m, g, l, ci in zip(mae, gain, lab, [B, Y, R]):
    ax[1].scatter(m, g, s=120, color=ci); ax[1].annotate(l, (m, g), textcoords="offset points", xytext=(6, 6), fontsize=9)
ax[1].set_xlabel("error against chronological age (MAE, years)"); ax[1].set_ylabel("gain in AUC")
ax[1].set_title("Boosted clock tracks age better than Ridge,\nbut predicts death worse", fontsize=10)
bands = ["20-39", "40-59", "60-79"]; before = [0.675, 0.647, 0.679]; after = [0.738, 0.748, 0.763]; x = np.arange(3)
ax[2].bar(x - 0.2, before, 0.4, color=GR, label="age + sex"); ax[2].bar(x + 0.2, after, 0.4, color=B, label="+ PhenoAge gap")
ax[2].set_xticks(x, bands); ax[2].set_ylim(0.5, 0.85); ax[2].set_xlabel("age band"); ax[2].set_ylabel("10-year death AUC")
ax[2].legend(frameon=False, fontsize=8); ax[2].set_title("Gain within every age band", fontsize=10)
style(ax); fig.tight_layout(); fig.savefig("clock_gains.png", dpi=160)
