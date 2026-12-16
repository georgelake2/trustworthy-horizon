"""Paper figures from the current outputs (no training):
F1_rollout_vs_teacher_forced: full-width E(k) to 10 min, rollout twin, one-step twin, persistence, linear and
    error floors; data E0_matched_run/outputs/final_curve_test_first3_methods.csv.
F2_type_dotplot: per-type E(1) and E(30), rollout twin with two-level 95% intervals, persistence, overtake step
    (replaces the per-type table and heatmap); data outputs_bootstrap/test_by_type_E1_E30_two_level.csv
    (type_interval_e1.py) and outputs/final_test_overtake_by_type_and_seed.csv.
F7_example_trajectories: compact 2 x 4 trajectory panels (LOCA 51 top, SGATR 51 bottom; plain titles with units) from
    outputs/final_example_trajectories.csv.
F8_rq2_in_band: per-rollout in-band share to 5 min, operational band (levels 7%), twin and persistence with
    two-level 95% intervals; data outputs_bootstrap/rq2_in_band_two_level.csv and
    outputs_rq2_per_rollout/rq2_per_rollout_summary.csv.
Run from "Final Update/":  python paper_figures_v2.py
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter  # noqa: E402

FIG = Path("outputs_figures")
FIG.mkdir(exist_ok=True)
INK, MUTED, GRID, BLUE = "#0b0b0b", "#52514e", "#e6e5e0", "#2a78d6"
ORANGE, GREY = "#eb6834", "#9a9893"
FS = 10
RC = {"font.family": "serif", "font.serif": ["Liberation Serif"], "mathtext.fontset": "stix",
      "font.size": FS, "axes.titlesize": FS, "axes.labelsize": FS, "xtick.labelsize": FS,
      "ytick.labelsize": FS, "legend.fontsize": FS, "pdf.fonttype": 42, "axes.edgecolor": MUTED,
      "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": INK, "axes.spines.top": False,
      "axes.spines.right": False, "figure.constrained_layout.use": True}
plain = FuncFormatter(lambda v, p: f"{v:g}")


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf")
    fig.savefig(FIG / f"{name}.png", dpi=200)
    plt.close(fig)


with plt.rc_context(RC):
    # Rollout versus error floor, full text width
    c = pd.read_csv("E0_matched_run/outputs/final_curve_test_first3_methods.csv")
    m = c["k"] / 6
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    ax.plot(m, c["linear extrapolation"], color=GREY, lw=1.3, ls="-.")
    ax.plot(m, c["persistence"], color=INK, lw=1.3, ls="--")
    ax.plot(m, c["one-step twin (E0), rollout"], color=ORANGE, lw=1.8)
    ax.plot(m, c["final twin, rollout"], color=BLUE, lw=1.8)
    ax.fill_between(m, c["final twin, rollout min"], c["final twin, rollout max"], color=BLUE, alpha=0.2, lw=0)
    ax.plot(m, c["one-step twin (E0), teacher-forced"], color=ORANGE, lw=1.1, ls=":")
    ax.plot(m, c["final twin, teacher-forced"], color=BLUE, lw=1.3, ls=":")
    ax.set_yscale("log"); ax.set_xlim(0, 10); ax.set_xticks(range(0, 11))
    ax.yaxis.set_major_formatter(plain); ax.yaxis.set_minor_formatter(NullFormatter())
    ax.axvline(5, color=MUTED, lw=0.6, ls=(0, (2, 2)))
    ax.set_xlabel("minutes ahead"); ax.set_ylabel("error E(k)")
    ax.grid(axis="y", color=GRID, lw=0.6)
    h = [Line2D([], [], color=INK, ls="--", lw=1.3), Line2D([], [], color=GREY, ls="-.", lw=1.3),
         Line2D([], [], color=ORANGE, lw=1.8), Line2D([], [], color=BLUE, lw=1.8),
         Line2D([], [], color=MUTED, lw=1.3, ls=":")]
    fig.legend(h, ["persistence", "linear", "one-step twin", "rollout twin", "error floor"],
               loc="outside right center", ncol=1, frameon=False)
    save(fig, "F1_rollout_vs_teacher_forced")

    # Per-type dot plot
    b = pd.read_csv("outputs_bootstrap/test_by_type_E1_E30_two_level.csv")
    ov = pd.read_csv("outputs/final_test_overtake_by_type_and_seed.csv")
    ov = ov[ov.model == "W5_K20"]
    b = b.assign(ratio=b["E(30)"] / b["persistence E(30)"]).sort_values("ratio", ascending=False)
    types = list(b.type)
    y = np.arange(len(types))
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.7), sharey=True)
    for ax, k, title in [(axes[0], "E(1)", "10 s ahead (step 1)"), (axes[1], "E(30)", "5 min ahead (step 30)")]:
        ax.hlines(y, b[f"{k} lo"], b[f"{k} hi"], color=BLUE, lw=2)
        ax.plot(b[k], y, "o", color=BLUE, ms=6, mec="white", mew=1, zorder=3)
        ax.plot(b[f"persistence {k}"], y, "D", color=INK, ms=5, mfc="white", mew=1.2, zorder=3)
        ax.set_xscale("log")
        ax.xaxis.set_major_formatter(plain)
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_title(title)
        ax.set_xlabel("error $E(k)$")
        ax.grid(axis="x", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
    axes[0].xaxis.set_major_locator(FixedLocator([0.02, 0.05, 0.1, 0.2, 0.5]))
    axes[1].xaxis.set_major_locator(FixedLocator([0.05, 0.1, 0.2, 0.5, 1]))
    axes[0].set_yticks(y, [f"{t} ({int(n)})" for t, n in zip(b.type, b.runs)])
    axes[0].invert_yaxis()
    for i, t in enumerate(types):
        s = ov[ov.type == t]["overtake step"]
        txt = f"{s.min()}" if s.min() == s.max() else f"{s.min()} to {s.max()}"
        axes[1].annotate(txt, (1.02, i), xycoords=("axes fraction", "data"), va="center", color=INK,
                         annotation_clip=False)
    axes[1].annotate("overtake\nstep", (1.02, -0.9), xycoords=("axes fraction", "data"), va="bottom",
                     color=MUTED, annotation_clip=False)
    h = [Line2D([], [], color=BLUE, marker="o", lw=2, ms=6, mec="white"),
         Line2D([], [], color=INK, marker="D", lw=0, ms=5, mfc="white", mew=1.2)]
    fig.legend(h, ["rollout twin (95% two-level interval)", "persistence"], loc="outside lower center", ncol=2,
               frameon=False)
    save(fig, "F2_type_dotplot")

    # RQ2 in-band share per rollout, operational band
    r = pd.read_csv("outputs_bootstrap/rq2_in_band_two_level.csv", index_col=0)
    sm = pd.read_csv("outputs_rq2_per_rollout/rq2_per_rollout_summary.csv")
    sm = sm[(sm.band == "operational") & (sm.method == "twin")].set_index("variable")
    names = {"PWR": "reactor power", "P": "RCS pressure", "LVPZ": "pressurizer level", "TAVG": r"$T_{\mathrm{avg}}$",
             "SCMA": "subcooling margin", "NSGA": "SG A level", "NSGB": "SG B level", "PSGA": "SG A pressure"}
    vs = list(r.index)
    y = np.arange(len(vs))
    fig, ax = plt.subplots(figsize=(6.5, 2.15))
    ax.hlines(y, r["pers lo"] * 100, r["pers hi"] * 100, color=INK, lw=1.5)
    ax.hlines(y, r["twin lo"] * 100, r["twin hi"] * 100, color=BLUE, lw=2)
    ax.plot(r["persistence in band"] * 100, y, "D", color=INK, ms=5, mfc="white", mew=1.2, zorder=3)
    ax.plot(r["twin in band"] * 100, y, "o", color=BLUE, ms=6, mec="white", mew=1, zorder=3)
    labels = [f"{names[v]} (±{sm.loc[v, 'tolerance']:.2g} {sm.loc[v, 'units']})".replace("±3.2 °C", "±3.2 °C")
              for v in vs]
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("rollouts within tolerance at every step to 5 minutes (%)")
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    h = [Line2D([], [], color=BLUE, marker="o", lw=2, ms=6, mec="white"),
         Line2D([], [], color=INK, marker="D", lw=1.5, ms=5, mfc="white", mew=1.2)]
    fig.legend(h, ["rollout twin (95% two-level interval)", "persistence"], loc="outside lower center", ncol=2,
               frameon=False)
    save(fig, "F8_rq2_in_band")
    # Example trajectories, compact
    d = pd.read_csv("outputs/final_example_trajectories.csv")
    panels = [("LOCA 51", v) for v in ("PWR", "P", "LVPZ", "WHPI")] + [("SGATR 51", v) for v in ("PWR", "P", "NSGA", "WTRA")]
    TITLES = {"PWR": "Reactor power (%)", "P": "RCS pressure (bar)", "LVPZ": "Pressurizer level (%)",
              "WHPI": "HPI flow (t/h)", "NSGA": "SG A level (%)", "WTRA": "SG A leak (t/h)"}
    fig, axes = plt.subplots(2, 4, figsize=(6.5, 3.7))
    for ax, (run, v) in zip(axes.flat, panels):
        q = d[(d.run == run) & (d.variable == v)]
        m = q.TIME / 60
        ax.fill_between(m, q["twin min"], q["twin max"], color=BLUE, alpha=0.25, lw=0)
        ax.plot(m, q.truth, color=INK, lw=1.3)
        ax.plot(m, q.persistence, color=MUTED, lw=1, ls="--")
        ax.plot(m, q["twin mean"], color=BLUE, lw=1.3)
        ax.set_title(TITLES[v])
        ax.set_xlabel("minutes")
        ax.set_xticks([0, 5, 10])
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
    h = [Line2D([], [], color=INK, lw=1.3), Line2D([], [], color=MUTED, lw=1, ls="--"), Line2D([], [], color=BLUE, lw=1.3)]
    fig.legend(h, ["truth", "persistence", "rollout twin"], loc="outside lower center", ncol=3, frameon=False)
    save(fig, "F7_example_trajectories")
print("saved to", FIG)
