import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
D = json.loads((HERE / "figures.json").read_text(encoding="utf-8"))

# Palette shared by all repos. OURS = our result; STOCK = baseline.
OURS, OURS_LIGHT, OURS_PALE = "#f47230", "#f9a77e", "#fcd3be"
STOCK, STOCK_DARK = "#8c8c8c", "#555555"
BLUE, SKY, GREEN, PURPLE = "#0072b2", "#56b4e9", "#009e73", "#cc79a7"
INK, MUTED = "#222222", "#666666"

plt.rcParams.update({
    "font.size": 11, "axes.titlesize": 12, "axes.labelsize": 11,
    "axes.edgecolor": "#cccccc", "axes.labelcolor": MUTED, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": INK, "figure.dpi": 150, "savefig.dpi": 150,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "font.family": "DejaVu Sans",
})


def clean(ax, grid="x"):
    ax.grid(axis=grid, color="#e6e6e6", lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def finish(fig, name, source, y=-0.06):
    fig.text(0.01, y, source, fontsize=8.5, color=MUTED, ha="left", va="top")
    fig.savefig(HERE / name, bbox_inches="tight", pad_inches=0.2, facecolor="white")
    plt.close(fig)


# 1. GPU time per frame against the refresh budget
s = D["shader_cost"]
budget = 1000 / s["refresh_hz"]
fig, ax = plt.subplots(figsize=(9.2, 3.2))
ys = list(range(len(s["ms"])))[::-1]
ax.barh(ys, s["ms"], color=[STOCK if v > budget else OURS for v in s["ms"]], height=0.62)
ax.set_yticks(ys, s["chains"])
for y, v in zip(ys, s["ms"]):
    ax.text(v + 0.15, y, f"{v} ms", va="center", fontsize=10,
            bbox=dict(facecolor="white", edgecolor="none", pad=1))
ax.axvline(budget, color=STOCK_DARK, linestyle="--", linewidth=1.2)
ax.text(budget + 0.1, ys[0] + 0.45, f"one refresh at {s['refresh_hz']} Hz: {budget:.2f} ms", fontsize=10, color=STOCK_DARK)
ax.set_xlim(0, 12.6)
ax.set_ylim(-0.5, len(ys) - 0.1)
ax.set_title("The old default needed two refreshes for one frame", loc="left")
clean(ax)
finish(fig, "shader-cost.png",
       "GPU time per 1080p frame shown at 1440p, RX 9070 XT, measured 2026-10-06 (scripts/adaptive-enhance.lua).", y=-0.03)

# 2. which CPU interpolation modes keep up
from matplotlib.patches import Rectangle
t = D["interpolation"]
fig, ax = plt.subplots(figsize=(8.4, 3.2))
for i, row in enumerate(t["percent"]):
    for j, v in enumerate(row):
        label = t["label"][i][j]
        full = label == "ok"
        ax.add_patch(Rectangle((j + 0.03, i + 0.05), 0.94, 0.9, color=OURS if full else "#e6e6e6"))
        ax.text(j + 0.5, i + 0.5, "full speed" if full else label, ha="center", va="center",
                color="white" if full else STOCK_DARK, fontsize=11)
ax.set_xlim(0, len(t["columns"]))
ax.set_ylim(len(t["rows"]), 0)
ax.set_xticks([j + 0.5 for j in range(len(t["columns"]))], t["columns"])
ax.xaxis.tick_top()
ax.set_yticks([i + 0.5 for i in range(len(t["rows"]))], t["rows"])
ax.tick_params(length=0)
for side in ax.spines.values():
    side.set_visible(False)
ax.set_title("Block matching to 90 fps is the one mode that always keeps up", loc="left", pad=28)
finish(fig, "interpolation.png",
       "MVTools on the CPU (Ryzen 7 7700), 180 Hz, shaders on. Grey: share of realtime reached. Measured 2026-10-07.", y=-0.02)
