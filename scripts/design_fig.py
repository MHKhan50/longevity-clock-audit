"""Study-design flow figure in the house colours (blue, yellow, red, light green)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

COL = {"blue": ("#dbe7f7", "#1f5fa8"), "yellow": ("#fdf3c4", "#b38a00"),
       "red": ("#f8d9d9", "#b3262b"), "green": ("#dff2d8", "#3f8f3a")}

def box(ax, x, y, w, h, title, lines, colour):
    fill, edge = COL[colour]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.015",
                                fc=fill, ec=edge, lw=1.3))
    ax.text(x + w / 2, y + h - 0.035, title, ha="center", va="top", fontsize=7.8,
            weight="bold", color=edge)
    ax.text(x + w / 2, y + h - 0.11, "\n".join(lines), ha="center", va="top",
            fontsize=6.4, linespacing=1.3, color="#222")

def arrow(ax, x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=11,
                                 lw=1.1, color="#555"))

def draw(columns, path, size=(8.0, 2.3)):
    """columns: list of (title, lines, colour). Drawn left to right with arrows."""
    fig, ax = plt.subplots(figsize=size)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    n = len(columns); gap = 0.025; w = (1 - gap * (n - 1)) / n
    for i, (t, lines, c) in enumerate(columns):
        x = i * (w + gap)
        box(ax, x, 0.02, w, 0.96, t, lines, c)
        if i:
            arrow(ax, x - gap + 0.002, 0.5, x - 0.002, 0.5)
    fig.savefig(path, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
