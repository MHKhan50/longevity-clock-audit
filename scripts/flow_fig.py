"""Vertical participant-flow diagram (STROBE style)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

EDGE = {"main": ("#ffffff", "#1F4E9C"), "excl": ("#fdf3c4", "#b38a00"), "end": ("#dff2d8", "#3f8f3a")}


def _box(ax, cx, cy, w, h, text, kind, bold_first=True):
    fill, edge = EDGE[kind]
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0.004,rounding_size=0.01",
                                fc=fill, ec=edge, lw=1.1))
    lines = text.split("\n")
    if bold_first:
        ax.text(cx, cy + h / 2 - 0.012, lines[0], ha="center", va="top", fontsize=8, weight="bold", color="#1a1a1a")
        if len(lines) > 1:
            ax.text(cx, cy + h / 2 - 0.038, "\n".join(lines[1:]), ha="center", va="top", fontsize=7.4,
                    color="#222", linespacing=1.3)
    else:
        ax.text(cx, cy, text, ha="center", va="center", fontsize=7.4, color="#222", linespacing=1.3)


def _arrow(ax, x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color="#444", lw=1, mutation_scale=9))


def draw(main, exclusions, final, path, size=(6.8, 6.4)):
    """main: list of (text, height); exclusions: {index_of_gap: text}; final: list of (text, height) side by side."""
    fig, ax = plt.subplots(figsize=size); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    cx, w, gap = 0.31, 0.56, 0.08
    y = 0.99; centres = []
    for t, h in main:
        cy = y - h / 2; _box(ax, cx, cy, w, h, t, "main"); centres.append((cy, h)); y = cy - h / 2 - gap
    for i in range(len(main) - 1):
        top = centres[i][0] - centres[i][1] / 2; bot = centres[i + 1][0] + centres[i + 1][1] / 2
        _arrow(ax, cx, top, cx, bot)
        if i in exclusions:
            my = (top + bot) / 2; t, h = exclusions[i]
            ax.plot([cx, 0.64], [my, my], color="#444", lw=1)
            _box(ax, 0.815, my, 0.35, h, t, "excl", bold_first=False)
            _arrow(ax, 0.62, my, 0.64, my)
    last = centres[-1][0] - centres[-1][1] / 2
    n = len(final); fw = 0.47; xs = [0.24, 0.76] if n == 2 else [cx]
    hmax = max(h for _, h in final); fy = last - gap - hmax / 2
    for (t, h), x in zip(final, xs):
        _box(ax, x, fy + (hmax - h) / 2, fw, h, t, "end")
        ax.annotate("", xy=(x, fy + hmax / 2), xytext=(cx, last), arrowprops=dict(arrowstyle="-|>", color="#444", lw=1,
                    mutation_scale=9, connectionstyle="arc3,rad=0"))
    ax.set_ylim(fy - hmax / 2 - 0.01, 1.0)
    fig.set_size_inches(size[0], size[1] * (1.01 - (fy - hmax / 2)))
    fig.savefig(path, bbox_inches="tight", pad_inches=0.03); plt.close(fig)
