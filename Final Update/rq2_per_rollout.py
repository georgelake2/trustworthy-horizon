"""RQ2 rescored per rollout (revision plan Part B item 3). No training: the saved final-twin models
(W5_K20, seeds 42, 1, 2, 3, 4) are reloaded and rolled out on the 201 test runs from the first-3-minute starts.

Run from inside "Final Update/" with the cs5533 venv:  python rq2_per_rollout.py
Outputs go to outputs_rq2_per_rollout/ ; nothing in outputs/ is changed.

Measures, per operator variable, for the twin and persistence:
  - share of rollouts within the band at 1, 3 and 5 minutes (reproduces rq2_share_within_tolerance.csv)
  - share of rollouts that stay within the band at every step up to 5 minutes (30 steps)
  - 90th and 95th percentile absolute error at 1, 3 and 5 minutes
  - H90 / H95: leading steps (cap 30) for which the 90th / 95th percentile error stays within the band
  - the same whole-rollout share and H90 by fault type
Bands: operational (SCMA from the stated root-sum-square, levels at the sourced 7 percent), strict as in the notebook,
and a sensitivity set with LVPZ and SG levels at the notebook's unsourced 5 percent.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

nb = json.load(open("Final_Update.ipynb"))
g = {"display": lambda *a, **k: None}
code = [c for c in nb["cells"] if c["cell_type"] == "code"]
# Setup (paths, seeds), data and split, evaluation tools
for cell in code:
    src = "".join(cell["source"])
    if src.startswith("import os") or src.startswith("split_v1 =") or src.startswith("K_EVAL = 60"):
        exec(src, g)
assert "rollout" in g and "z1" in g

OUT = Path("outputs_rq2_per_rollout")
OUT.mkdir(exist_ok=True)
np_ = np
test_keys, z1, raw, pad, PAD = g["test_keys"], g["z1"], g["raw"], g["pad"], g["PAD"]
FIRST_3_MIN, rollout, VAR_INDEX = g["FIRST_3_MIN"], g["rollout"], g["VAR_INDEX"]
mean1, sigma1 = g["mean1"], g["sigma1"]
SEEDS = [42, 1, 2, 3, 4]
models = {s: g["load_twin"](g["MODEL_DIR"] / f"W5_K20_seed{s}.pt", 5) for s in SEEDS}

RQ2_VARS = ["PWR", "P", "LVPZ", "TAVG", "SCMA", "NSGA", "NSGB", "PSGA"]
UNITS = {"PWR": "%", "P": "bar", "LVPZ": "%", "TAVG": "°C", "SCMA": "°C", "NSGA": "%", "NSGB": "%", "PSGA": "bar"}
PSI_TO_BAR, TSAT_SLOPE = 0.0689476, 0.52
TOL_OPERATIONAL = {"PWR": 2.0, "P": 4.5, "LVPZ": 5.0, "TAVG": 2.2, "SCMA": 3.0, "NSGA": 5.0, "NSGB": 5.0, "PSGA": 2.0}
strict_p, strict_t = 0.01 * 1000 * PSI_TO_BAR, 0.01 * 100 * 5 / 9
TOL_STRICT = {"PWR": 0.01 * 120, "P": strict_p, "LVPZ": 1.0, "TAVG": strict_t,
              "SCMA": float(np.hypot(strict_p * TSAT_SLOPE, strict_t)), "NSGA": 2.0, "NSGB": 2.0,
              "PSGA": 0.01 * 1200 * PSI_TO_BAR}
# The notebook hard-coded SCMA at 3.0; the paper defines it as the root-sum-square of the pressure band through the
# saturation slope and the Tavg band, which is 3.21. The rescore uses 3.21 and keeps 3.0 only for the reproduction check.
TOL_NOTEBOOK = dict(TOL_OPERATIONAL)
# Pressurizer and SG levels use the 7 percent error of BVPS-2 UFSAR Sec. 15.2.8.2 (George, 2026-12-15: "defensible");
# the notebook's 5 percent had no source and is kept as a sensitivity band
TOL_OPERATIONAL = {**TOL_OPERATIONAL, "SCMA": float(np.hypot(4.5 * TSAT_SLOPE, 2.2)), "LVPZ": 7.0, "NSGA": 7.0, "NSGB": 7.0}
TOL_LEVELS5 = {**TOL_OPERATIONAL, "LVPZ": 5.0, "NSGA": 5.0, "NSGB": 5.0}
BANDS = {"operational": TOL_OPERATIONAL, "strict": TOL_STRICT, "operational, levels 5%": TOL_LEVELS5}
J = [VAR_INDEX[v] for v in RQ2_VARS]
K = 30


def to_raw(u):
    return u * sigma1 + mean1


# Absolute errors in physical units: twin[seed] and persistence, each a list over runs of (starts x K x 8)
twin = {s: [] for s in SEEDS}
pers, run_type = [], []
for key in test_keys:
    z = z1[key]
    starts = np.arange(PAD, len(z) - 1)
    starts = starts[FIRST_3_MIN(starts)]
    if len(starts) == 0:
        continue
    x = pad(raw[key])[:, J]
    truth = np.full((len(starts), K, len(J)), np.nan)
    for k in range(1, K + 1):
        ok = starts + k < len(z)
        truth[ok, k - 1] = x[starts[ok] + k]
    pers.append(np.abs(x[starts][:, None, :] - truth))
    for s in SEEDS:
        twin[s].append(np.abs(to_raw(rollout(models[s], z, starts, K))[..., J] - truth))
    run_type.append(key[0])
run_type = np.array(run_type)
n_runs = len(pers)
starts_per_run = np.array([len(p) for p in pers])
nan_share = np.mean(np.concatenate([np.isnan(p).any(axis=(1, 2)) for p in pers]))
print(f"{n_runs} runs, starts per run {starts_per_run.min()} to {starts_per_run.max()}, "
      f"rollouts with any step past the run end: {nan_share:.4f}")


def pooled(method, seeds=None, sel=None):
    # Rollouts x K x 8, pooled over runs (and seeds for the twin)
    idx = range(n_runs) if sel is None else np.flatnonzero(sel)
    if method == "persistence":
        return np.concatenate([pers[i] for i in idx])
    return np.concatenate([twin[s][i] for s in (seeds or SEEDS) for i in idx])


def lead(ok):
    ok = np.asarray(ok)
    return int(np.argmin(ok)) if not ok.all() else len(ok)


def whole_share(e, tol_vec):
    # Share of rollouts within the band at every step to 5 min (steps past the run end ignored)
    within = (e <= tol_vec) | np.isnan(e)
    return within.all(axis=1).mean(axis=0)


def share_at(method, tol_vec, seeds=None):
    # Run-weighted share within band at each k (as in notebook cell 81)
    per_run = []
    for i in range(n_runs):
        e = pers[i] if method == "persistence" else np.concatenate([twin[s][i] for s in (seeds or SEEDS)])
        w = np.where(np.isnan(e), np.nan, (e <= tol_vec).astype(float))
        per_run.append(np.nanmean(w, axis=0))
    return np.nanmean(np.stack(per_run), axis=0)


rows = []
for band, tol in BANDS.items():
    tv = np.array([tol[v] for v in RQ2_VARS])
    for method in ("twin", "persistence"):
        e = pooled(method)
        share = share_at(method, tv)
        whole = whole_share(e, tv)
        q90, q95 = np.nanpercentile(e, 90, axis=0), np.nanpercentile(e, 95, axis=0)
        if method == "twin":
            seed_h90 = np.array([[lead(np.nanpercentile(pooled("twin", [s]), 90, axis=0)[:, j] <= tv[j])
                                  for j in range(len(J))] for s in SEEDS])
            seed_whole = np.array([whole_share(pooled("twin", [s]), tv) for s in SEEDS])
        for j, v in enumerate(RQ2_VARS):
            r = {"band": band, "method": method, "variable": v, "units": UNITS[v], "tolerance": tv[j],
                 "share within at 1 min": share[5, j], "share within at 3 min": share[17, j],
                 "share within at 5 min": share[29, j], "share within all 30 steps": whole[j],
                 "p90 at 1 min": q90[5, j], "p90 at 3 min": q90[17, j], "p90 at 5 min": q90[29, j],
                 "p95 at 5 min": q95[29, j],
                 "H90 (cap 30)": lead(q90[:, j] <= tv[j]), "H95 (cap 30)": lead(q95[:, j] <= tv[j]),
                 "mean abs error at 5 min": np.nanmean(e[:, 29, j])}
            if method == "twin":
                r.update({"H90 seed min": seed_h90[:, j].min(), "H90 seed max": seed_h90[:, j].max(),
                          "share all 30 seed min": seed_whole[:, j].min(), "share all 30 seed max": seed_whole[:, j].max()})
            rows.append(r)
summary = pd.DataFrame(rows)
summary.to_csv(OUT / "rq2_per_rollout_summary.csv", index=False)

type_rows = []
for band in ("operational", "strict"):
    tv = np.array([BANDS[band][v] for v in RQ2_VARS])
    for t in sorted(set(run_type)):
        sel = run_type == t
        for method in ("twin", "persistence"):
            e = pooled(method, sel=sel)
            whole = whole_share(e, tv)
            q90 = np.nanpercentile(e, 90, axis=0)
            for j, v in enumerate(RQ2_VARS):
                type_rows.append({"band": band, "type": t, "runs": int(sel.sum()), "method": method, "variable": v,
                                  "share within all 30 steps": whole[j], "H90 (cap 30)": lead(q90[:, j] <= tv[j]),
                                  "p90 at 5 min": q90[29, j]})
by_type = pd.DataFrame(type_rows)
by_type.to_csv(OUT / "rq2_per_rollout_by_type.csv", index=False)

# Check against the notebook's saved share table (operational and strict, 1/3/5 min)
old = pd.read_csv(g["OUT_DIR"] / "rq2_share_within_tolerance.csv")
worst = 0.0
for _, o in old.iterrows():
    tv = np.array([(TOL_NOTEBOOK if o["band"] == "operational" else TOL_STRICT)[v] for v in RQ2_VARS])
    share = share_at(o["method"], tv, None if o["method"] == "twin" else None)
    kk = int(o["minutes ahead"]) * 6 - 1
    worst = max(worst, max(abs(share[kk, j] - o[v]) for j, v in enumerate(RQ2_VARS)))
print(f"Largest difference from saved rq2_share_within_tolerance.csv: {worst:.4f}")

pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 30)
cols = ["share within at 1 min", "share within at 5 min", "share within all 30 steps", "p90 at 5 min", "p95 at 5 min",
        "H90 (cap 30)", "H95 (cap 30)"]
for band in BANDS:
    print(f"\n== {band}")
    d = summary[summary["band"] == band].set_index(["variable", "method"])
    print(d[["tolerance"] + cols + ["H90 seed min", "H90 seed max", "share all 30 seed min", "share all 30 seed max"]].round(3).to_string())
for band in ("operational", "strict"):
    for col in ("share within all 30 steps", "H90 (cap 30)"):
        print(f"\n== by type, {band}, {col}")
        d = by_type[by_type["band"] == band].pivot_table(index=["type", "method"], columns="variable", values=col)[RQ2_VARS]
        print(d.round(2).to_string())
