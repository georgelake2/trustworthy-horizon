"""Print figures for the Update 2 memo, drawn from saved outputs only.

(a) ../figures/memo_rollout_vs_teacher_forced.png  from outputs/curve_test_first3_methods.csv (notebook Section 11)
(b) ../figures/memo_type_heatmap.png               from outputs/memo_type_curves.csv (type_curves.py)

Run from this folder: python memo_figures.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

UPDATE2 = Path(__file__).resolve().parent.parent
OUT = UPDATE2 / "outputs"
FIG = UPDATE2 / "figures"

# Ink and series colors (validated default palette: slot 1 blue, slot 2 orange; neutral greys for references)
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e6e5e0"
BLUE, ORANGE, GREY = "#2a78d6", "#eb6834", "#9a9893"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "xtick.labelsize": 7.5,
                     "ytick.labelsize": 7.5, "legend.fontsize": 7, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})
SIZE = (3.6, 2.55)

# ---------- (a) rollout vs teacher-forced vs baselines ----------
c = pd.read_csv(OUT / "curve_test_first3_methods.csv")
minutes = c["k"] / 6
fig, ax = plt.subplots(figsize=(3.6, 2.1))
ax.plot(minutes, c["linear extrapolation"], color=GREY, lw=1.3, ls="-.", label="linear")
ax.plot(minutes, c["persistence"], color=INK, lw=1.3, ls="--", label="persistence")
ax.plot(minutes, c["E0 baseline, rollout"], color=ORANGE, lw=1.8, label="one-step: rollout")
ax.plot(minutes, c["K10 long, rollout"], color=BLUE, lw=1.8, label="rollout-trained: rollout")
ax.plot(minutes, c["E0 baseline, teacher-forced"], color=ORANGE, lw=1.1, ls=":", label="one-step: teacher-forced")
ax.plot(minutes, c["K10 long, teacher-forced"], color=BLUE, lw=1.3, ls=":", label="rollout-trained: teacher-forced")
ax.set_yscale("log")
ax.set_ylim(0.02, 20)
ax.set_xlim(0, 10)
ax.axvline(5, color=MUTED, lw=0.6, ls=(0, (2, 2)))
ax.text(5.1, 13, "5-min window", color=MUTED, fontsize=6.5, va="center")
ax.set_xlabel("minutes ahead")
ax.set_ylabel("error E(k), log scale")
ax.grid(axis="y", color=GRID, lw=0.6)
ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.24), ncol=3, frameon=False, handlelength=1.8, columnspacing=0.8, fontsize=6.3)
fig.savefig(FIG / "memo_rollout_vs_teacher_forced.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# ---------- (b) per-type heatmap: twin error / persistence error ----------
t = pd.read_csv(OUT / "memo_type_curves.csv")
order = ["LOCA", "LOCAC", "RW", "FLB", "LR", "RI", "SLBIC", "SGATR", "SGBTR", "LLB"]
ratio = np.array([t[t["type"] == ty].sort_values("k").eval("twin / persistence").to_numpy() for ty in order])
# Diverging blue <-> red with a neutral grey midpoint at ratio 1 (twin = persistence)
cmap = LinearSegmentedColormap.from_list("div", ["#104281", "#3987e5", "#f0efec", "#e34948", "#8f1d1c"])
norm = TwoSlopeNorm(vmin=np.log2(1 / 8), vcenter=0, vmax=np.log2(4))
fig, ax = plt.subplots(figsize=SIZE)
im = ax.imshow(np.log2(ratio), aspect="auto", cmap=cmap, norm=norm, interpolation="nearest",
               extent=(0, 10, len(order) - 0.5, -0.5))
ax.set_yticks(range(len(order)), order)
ax.set_xlabel("minutes ahead")
ax.axvline(5, color=INK, lw=0.6, ls=(0, (2, 2)))
ax.axhline(6.5, color=INK, lw=0.8)
ax.text(10.15, 8, "slow", rotation=90, va="center", fontsize=6.5, color=MUTED)
ax.spines["top"].set_visible(True)
ax.spines["right"].set_visible(True)
cb = fig.colorbar(im, ax=ax, pad=0.08, fraction=0.06)
ticks = [1 / 8, 1 / 4, 1 / 2, 1, 2, 4]
cb.set_ticks(np.log2(ticks), labels=["1/8", "1/4", "1/2", "1", "2", "4"])
cb.set_label("twin error ÷ persistence error", fontsize=7)
cb.ax.tick_params(labelsize=7)
cb.outline.set_edgecolor(MUTED)
fig.savefig(FIG / "memo_type_heatmap.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# Facts the memo text cites from this figure
for ty, r in zip(order, ratio):
    lose = np.flatnonzero(r >= 1) + 1
    print(f"{ty:6s} twin >= persistence at k = {lose.tolist()[:8]}{' ...' if len(lose) > 8 else ''}; ratio at 5 min {r[29]:.2f}, 10 min {r[59]:.2f}")
