"""Two-level bootstrap (revision plan Part B item 4). No training: saved models are reloaded and rescored.

Each resample draws test runs with replacement within each fault type (stratified) and, independently for each
model, draws its 5 seeds with replacement; the statistic is computed on the resampled seed-mean, run-mean curve.
Differences and ratios between models are paired on the same run draw. 2,000 resamples, 95% percentile intervals.
A sensitivity version resamples blocks of 4 adjacent-severity runs within each type instead of single runs.

Models: final twin W5_K20 (outputs/models), E0 with matched stopping E0r_W5_K1 (E0_matched_run/outputs/models),
direct 30-step baseline (outputs_direct/models, if trained), split-v2 final twin v2_W5_K20 (held-out runs).

Run from inside "Final Update/" with the cs5533 venv:  python two_level_bootstrap.py
Outputs go to outputs_bootstrap/ ; nothing in outputs/ is changed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn

nb = json.load(open("Final_Update.ipynb"))
g = {"display": lambda *a, **k: None}
for cell in nb["cells"]:
    if cell["cell_type"] != "code":
        continue
    src = "".join(cell["source"])
    if src.startswith("import os") or src.startswith("split_v1 =") or src.startswith("K_EVAL = 60"):
        exec(src, g)
sys.path.insert(0, ".")
from direct_model import DirectTwin, direct_errors  # noqa: E402

OUT = Path("outputs_bootstrap")
OUT.mkdir(exist_ok=True)
DEVICE, PAD, ONSET_ROW = g["DEVICE"], g["PAD"], g["ONSET_ROW"]
z1, raw, pad, test_keys, VAR_INDEX = g["z1"], g["raw"], g["pad"], g["test_keys"], g["VAR_INDEX"]
mean1, sigma1 = g["mean1"], g["sigma1"]
FIRST_3_MIN, per_run, evaluate, rollout = g["FIRST_3_MIN"], g["per_run"], g["evaluate"], g["rollout"]
SEEDS = [42, 1, 2, 3, 4]
N_BOOT = 2000
K = 60


def load(path, W=5):
    return g["load_twin"](path, W)


models = {"final": {s: load(Path(f"outputs/models/W5_K20_seed{s}.pt")) for s in SEEDS},
          "E0": {s: load(Path(f"E0_matched_run/outputs/models/E0r_W5_K1_seed{s}.pt")) for s in SEEDS}}

# Test errors: (seeds, runs, K) arrays per model for rollout and teacher-forced; persistence (runs, K)
series = {k: z1[k] for k in test_keys}
base = g["baseline_table"](series, K)
curves = {}
for name, ms in models.items():
    roll, tf = [], []
    for s in SEEDS:
        errs = evaluate(ms[s], series, base, K)
        roll.append(per_run(errs, FIRST_3_MIN, test_keys, "twin")[0])
        tf.append(per_run(errs, FIRST_3_MIN, test_keys, "teacher-forced")[0])
        if name == "final" and s == SEEDS[0]:
            curves["persistence"] = per_run(errs, FIRST_3_MIN, test_keys, "persistence")[0]
    curves[name], curves[name + " floor"] = np.stack(roll), np.stack(tf)
direct_paths = {s: Path(f"outputs_direct/models/direct_W5_H30_seed{s}.pt") for s in SEEDS}
HAVE_DIRECT = all(p.exists() for p in direct_paths.values())
if HAVE_DIRECT:
    d = []
    for s in SEEDS:
        m = DirectTwin(5).to(DEVICE)
        m.load_state_dict(torch.load(direct_paths[s], map_location=DEVICE))
        d.append(direct_errors(m.eval(), g, test_keys))
    # Direct output stops at 30 steps; pad to K with NaN
    d = np.stack(d)
    curves["direct"] = np.concatenate([d, np.full(d.shape[:2] + (K - d.shape[2],), np.nan)], axis=2)
print("Test curves:", {k: v.shape for k, v in curves.items()}, flush=True)

run_type = np.array([k[0] for k in test_keys])
run_sev = np.array([abs(k[1]) for k in test_keys])


def run_draws(types, sev, rng, block=None):
    # One resample of run indices, stratified by fault type; block = size of adjacent-severity blocks (None = runs)
    out = []
    for t in np.unique(types):
        idx = np.flatnonzero(types == t)
        if block is None:
            out.append(rng.choice(idx, size=len(idx)))
        else:
            idx = idx[np.argsort(sev[idx])]
            blocks = [idx[i:i + block] for i in range(0, len(idx), block)]
            pick = rng.integers(0, len(blocks), size=len(blocks))
            out.append(np.concatenate([blocks[i] for i in pick]))
    return np.concatenate(out)


def skill(t, p, cap=30):
    better = (np.asarray(t) < np.asarray(p))[:cap]
    return int(np.argmin(better)) if not better.all() else len(better)


def stats(c, rows=None):
    # Statistic vector from one draw: c maps name -> (seeds, runs, K) or (runs, K) arrays already indexed
    m = {k: (np.nanmean(v, axis=(0, 1)) if v.ndim == 3 else np.nanmean(v, axis=0)) for k, v in c.items()}
    p = m["persistence"]
    out = {"persistence E(1)": p[0], "persistence E(10)": p[9], "persistence E(30)": p[29]}
    for name in [n for n in ("final", "E0", "direct") if n in m]:
        e = m[name]
        out.update({f"{name} E(1)": e[0], f"{name} E(10)": e[9], f"{name} E(30)": e[29],
                    f"{name} skill (cap 30)": skill(e, p)})
        out[f"{name} - persistence E(30)"] = e[29] - p[29]
        out[f"{name} - persistence E(1)"] = e[0] - p[0]
    out["E0 / final E(30)"] = m["E0"][29] / m["final"][29]
    out["final - E0 E(1)"] = m["final"][0] - m["E0"][0]
    out["final floor E(30)"], out["E0 floor E(30)"] = m["final floor"][29], m["E0 floor"][29]
    out["final rollout / floor E(30)"] = m["final"][29] / m["final floor"][29]
    out["E0 rollout / floor E(30)"] = m["E0"][29] / m["E0 floor"][29]
    if "direct" in m:
        out["direct / final E(30)"] = m["direct"][29] / m["final"][29]
        out["final - direct E(30)"] = m["final"][29] - m["direct"][29]
        out["final - direct E(1)"] = m["final"][0] - m["direct"][0]
        out["final - direct E(10)"] = m["final"][9] - m["direct"][9]
    return out


def paired_seed_boot(c, types, sev, seed=0, block=None, n=N_BOOT):
    # Same as boot, but a model's rollout and floor curves use the same seed draw
    rng = np.random.default_rng(seed)
    point = stats(c)
    draws = []
    groups = {"final": ["final", "final floor"], "E0": ["E0", "E0 floor"], "direct": ["direct"]}
    for _ in range(n):
        r = run_draws(types, sev, rng, block)
        cc = {"persistence": c["persistence"][r]}
        for members in groups.values():
            if members[0] not in c:
                continue
            s = rng.integers(0, len(SEEDS), size=len(SEEDS))
            for k in members:
                cc[k] = c[k][s][:, r]
        draws.append(stats(cc))
    d = pd.DataFrame(draws)
    return pd.DataFrame({"point": pd.Series(point), "lo": d.quantile(0.025), "hi": d.quantile(0.975)})


main = paired_seed_boot(curves, run_type, run_sev, seed=0)
main.to_csv(OUT / "test_two_level.csv")
blk = paired_seed_boot(curves, run_type, run_sev, seed=1, block=4)
blk.to_csv(OUT / "test_two_level_blocks4.csv")
print("\n== Test, two-level (runs within type x seeds)")
print(main.round(4).to_string())
print("\n== Test, blocks of 4 adjacent-severity runs x seeds")
print(blk.round(4).to_string(), flush=True)

# Per fault type: final twin E(30) and skill
type_rows = []
for t in np.unique(run_type):
    sel = run_type == t
    rng = np.random.default_rng(5)
    f, p = curves["final"][:, sel], curves["persistence"][sel]
    vals = []
    for _ in range(N_BOOT):
        r = rng.choice(np.arange(sel.sum()), size=sel.sum())
        s = rng.integers(0, len(SEEDS), size=len(SEEDS))
        fm, pm = np.nanmean(f[s][:, r], axis=(0, 1)), np.nanmean(p[r], axis=0)
        vals.append((fm[29], skill(fm, pm), fm[29] - pm[29]))
    vals = np.array(vals)
    fm, pm = np.nanmean(f, axis=(0, 1)), np.nanmean(p, axis=0)
    type_rows.append({"type": t, "runs": int(sel.sum()), "E(30)": fm[29],
                      "E(30) lo": np.percentile(vals[:, 0], 2.5), "E(30) hi": np.percentile(vals[:, 0], 97.5),
                      "persistence E(30)": pm[29], "skill": skill(fm, pm),
                      "skill lo": np.percentile(vals[:, 1], 2.5), "skill hi": np.percentile(vals[:, 1], 97.5),
                      "diff hi": np.percentile(vals[:, 2], 97.5)})
by_type = pd.DataFrame(type_rows)
by_type.to_csv(OUT / "test_by_type_two_level.csv", index=False)
print("\n== By type, final twin")
print(by_type.round(3).to_string(), flush=True)

# Held-out severities (split v2 twin) and the 40 band runs
split_v2 = pd.read_csv("outputs/split_v2_heldout.csv")
held = split_v2[split_v2["split"] == "test"]
held_keys = list(zip(held["type"], held["severity"]))
norm2 = pd.read_csv("outputs/norm_stats_v2.csv", index_col=0)
mean2, sigma2 = norm2["mean"].to_numpy(), norm2["std"].to_numpy()


class InV1Units(nn.Module):
    def __init__(self, twin):
        super().__init__()
        self.twin, self.W = twin, twin.W
        self.register_buffer("a", torch.tensor(sigma1 / sigma2, dtype=torch.float32, device=DEVICE))
        self.register_buffer("b", torch.tensor((mean1 - mean2) / sigma2, dtype=torch.float32, device=DEVICE))

    def forward(self, window):
        return (self.twin(window * self.a + self.b) - self.b) / self.a


held_series = {k: z1[k] for k in held_keys}
base_h = g["baseline_table"](held_series, 30)
hv2, hp = [], None
for s in SEEDS:
    errs = evaluate(InV1Units(load(Path(f"outputs/models/v2_W5_K20_seed{s}.pt"))), held_series, base_h, 30)
    hv2.append(per_run(errs, FIRST_3_MIN, held_keys, "twin")[0])
    if hp is None:
        hp = per_run(errs, FIRST_3_MIN, held_keys, "persistence")[0]
hv2 = np.stack(hv2)
held_type = np.array([k[0] for k in held_keys])
held_sev = np.array([abs(k[1]) for k in held_keys])
HELD_MIN = {t: held_sev[held_type == t].min() for t in np.unique(held_type)}
band = [i for i, k in enumerate(test_keys) if abs(k[1]) >= HELD_MIN[k[0]]]
band_in_held = [held_keys.index(test_keys[i]) for i in band]
print(f"\nHeld-out runs {len(held_keys)}, band runs {len(band)}", flush=True)

rng = np.random.default_rng(7)
held_draws, band_draws = [], []
for _ in range(N_BOOT):
    r = run_draws(held_type, held_sev, rng)
    s = rng.integers(0, 5, size=5)
    m, p = np.nanmean(hv2[s][:, r], axis=(0, 1)), np.nanmean(hp[r], axis=0)
    held_draws.append({"v2 E(1)": m[0], "v2 E(30)": m[29], "v2 - persistence E(1)": m[0] - p[0],
                       "v2 - persistence E(30)": m[29] - p[29], "persistence E(30)": p[29]})
    bt = np.array([test_keys[i][0] for i in band])
    bs = np.array([abs(test_keys[i][1]) for i in band])
    rb = run_draws(bt, bs, rng)
    s1, s2 = rng.integers(0, 5, size=5), rng.integers(0, 5, size=5)
    v1 = np.nanmean(curves["final"][s1][:, np.array(band)[rb]], axis=(0, 1))
    v2 = np.nanmean(hv2[s2][:, np.array(band_in_held)[rb]], axis=(0, 1))
    band_draws.append({"band v1 E(10)": v1[9], "band v2 E(10)": v2[9], "band v1 E(30)": v1[29], "band v2 E(30)": v2[29],
                       "band v2 / v1 E(10)": v2[9] / v1[9], "band v2 / v1 E(30)": v2[29] / v1[29]})
pt_m, pt_p = np.nanmean(hv2, axis=(0, 1)), np.nanmean(hp, axis=0)
v1p = np.nanmean(curves["final"][:, band], axis=(0, 1))
v2p = np.nanmean(hv2[:, band_in_held], axis=(0, 1))
points = {"v2 E(1)": pt_m[0], "v2 E(30)": pt_m[29], "v2 - persistence E(1)": pt_m[0] - pt_p[0],
          "v2 - persistence E(30)": pt_m[29] - pt_p[29], "persistence E(30)": pt_p[29],
          "band v1 E(10)": v1p[9], "band v2 E(10)": v2p[9], "band v1 E(30)": v1p[29], "band v2 E(30)": v2p[29],
          "band v2 / v1 E(10)": v2p[9] / v1p[9], "band v2 / v1 E(30)": v2p[29] / v1p[29]}
d = pd.concat([pd.DataFrame(held_draws), pd.DataFrame(band_draws)], axis=1)
held_out = pd.DataFrame({"point": pd.Series(points), "lo": d.quantile(0.025), "hi": d.quantile(0.975)})
held_out.to_csv(OUT / "heldout_two_level.csv")
ht_rows = []
for t in np.unique(held_type):
    sel = np.flatnonzero(held_type == t)
    rng_t = np.random.default_rng(8)
    v = []
    for _ in range(N_BOOT):
        r = rng_t.choice(sel, size=len(sel))
        s = rng_t.integers(0, 5, size=5)
        v.append(np.nanmean(hv2[s][:, r], axis=(0, 1))[29])
    ht_rows.append({"type": t, "runs": len(sel), "v2 E(30)": np.nanmean(hv2[:, sel], axis=(0, 1))[29],
                    "lo": np.percentile(v, 2.5), "hi": np.percentile(v, 97.5),
                    "persistence E(30)": np.nanmean(hp[sel], axis=0)[29]})
pd.DataFrame(ht_rows).to_csv(OUT / "heldout_by_type_two_level.csv", index=False)
print("\n== Held-out by type, v2 twin E(30)")
print(pd.DataFrame(ht_rows).round(3).to_string())
print("\n== Held-out (split v2) and band runs")
print(held_out.round(4).to_string(), flush=True)

# RQ2: per-run share of starts in band at every step to 5 min, twin (seeds, runs, 8) and persistence (runs, 8)
RQ2_VARS = ["PWR", "P", "LVPZ", "TAVG", "SCMA", "NSGA", "NSGB", "PSGA"]
TOL = np.array([2.0, 4.5, 7.0, 2.2, float(np.hypot(4.5 * 0.52, 2.2)), 7.0, 7.0, 2.0])
J = [VAR_INDEX[v] for v in RQ2_VARS]
tw, pe = [], []
for key in test_keys:
    z = z1[key]
    starts = np.arange(PAD, len(z) - 1)
    starts = starts[FIRST_3_MIN(starts)]
    x = pad(raw[key])[:, J]
    truth = np.stack([x[starts + k] for k in range(1, 31)], axis=1)
    pe.append((np.abs(x[starts][:, None] - truth) <= TOL).all(axis=1).mean(axis=0))
    tw.append([(np.abs((rollout(models["final"][s], z, starts, 30) * sigma1 + mean1)[..., J] - truth) <= TOL)
               .all(axis=1).mean(axis=0) for s in SEEDS])
tw, pe = np.stack(tw, axis=1), np.stack(pe)
rng = np.random.default_rng(9)
dr = []
for _ in range(N_BOOT):
    r = run_draws(run_type, run_sev, rng)
    s = rng.integers(0, 5, size=5)
    a, b = tw[s][:, r].mean(axis=(0, 1)), pe[r].mean(axis=0)
    dr.append(np.concatenate([a, b, a - b]))
dr = np.array(dr)
pa, pb = tw.mean(axis=(0, 1)), pe.mean(axis=0)
rq2 = pd.DataFrame({"twin in band": pa, "twin lo": np.percentile(dr[:, :8], 2.5, axis=0),
                    "twin hi": np.percentile(dr[:, :8], 97.5, axis=0), "persistence in band": pb,
                    "pers lo": np.percentile(dr[:, 8:16], 2.5, axis=0), "pers hi": np.percentile(dr[:, 8:16], 97.5, axis=0),
                    "twin - persistence": pa - pb, "diff lo": np.percentile(dr[:, 16:], 2.5, axis=0),
                    "diff hi": np.percentile(dr[:, 16:], 97.5, axis=0)}, index=RQ2_VARS)
rq2.to_csv(OUT / "rq2_in_band_two_level.csv")
print("\n== RQ2 in-band share (operational, levels 7%), two-level")
print(rq2.round(3).to_string())
