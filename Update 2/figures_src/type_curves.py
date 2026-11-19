"""Per-fault-type error curves for the memo heatmap (Update 2).

Reuses the evaluation of Update2_Evidence.ipynb (Sections 3 and 10) on the saved K10 long models:
for every test run, roll out 60 steps from each start in the first 3 minutes after onset, take the
RMS error over the 96 variables (training-sigma units), average over starts, then average each run
over the 5 seeds, then average runs within a fault type. Persistence is scored the same way.

Writes ../outputs/memo_type_curves.csv (type, k, twin, persistence) and checks the values against
../outputs/test_bootstrap.csv (notebook Section 10), which uses the same seed-averaged curves.

Run from this folder: python type_curves.py   (CPU is fine, a few minutes)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn

HERE = Path(__file__).resolve().parent
UPDATE2 = HERE.parent
PROJECT = UPDATE2.parent
OPS_DIR = Path.home() / "data/NuclearPowerPlantAccidentData/Operation_csv_data"
W, K, ONSET = 10, 60, 11
SEEDS = [42, 1, 2, 3, 4]
TYPES = ["FLB", "LLB", "LOCA", "LOCAC", "LR", "RI", "RW", "SGATR", "SGBTR", "SLBIC"]

split = pd.read_csv(PROJECT / "Update 1/outputs/provisional_split_v1.csv")
norm = pd.read_csv(PROJECT / "Update 1/outputs/norm_stats_v1.csv", index_col=0)
VARS = list(norm.index)
mean, sigma = norm["mean"].to_numpy(), norm["std"].to_numpy()
test = split[split["split"] == "test"]


class LSTMTwin(nn.Module):
    # Same network as the notebook: next state = last state + predicted change
    def __init__(self):
        super().__init__()
        self.lstm = nn.LSTM(96, 128, batch_first=True)
        self.head = nn.Linear(128, 96)

    def forward(self, window):
        out, _ = self.lstm(window)
        return window[:, -1, :] + self.head(out[:, -1, :])


def load(seed):
    model = LSTMTwin()
    state = torch.load(UPDATE2 / f"outputs/models/K10 long_seed{seed}.pt", map_location="cpu")
    model.load_state_dict(state)
    return model.eval()


@torch.no_grad()
def rollout(model, z, starts):
    # Predictions 1..K steps after each start, fed back on its own outputs
    window = torch.tensor(np.stack([z[s - W + 1:s + 1] for s in starts]))
    preds = []
    for _ in range(K):
        nxt = model(window)
        preds.append(nxt)
        window = torch.cat([window[:, 1:], nxt[:, None, :]], dim=1)
    return torch.stack(preds, dim=1).numpy()


def rms(diff):
    return np.sqrt((diff ** 2).mean(axis=-1))


def run_curve(errors_by_start):
    # Mean over start points per k (NaN where the run has ended)
    return np.nanmean(errors_by_start, axis=0)


models = {seed: load(seed) for seed in SEEDS}
rows = []
for t in TYPES:
    twin_runs, pers_runs = [], []
    for _, r in test[test["type"] == t].iterrows():
        raw = pd.read_csv(OPS_DIR / t / f"{r['severity']}.csv", usecols=["TIME"] + VARS)[VARS].to_numpy(float)
        z = ((raw - mean) / sigma).astype("float32")
        # Starts in the first 3 minutes after onset (rows 11 to 28), as in the notebook
        starts = np.arange(ONSET, min(ONSET + 18, len(z) - 1))
        e_pers = np.full((len(starts), K), np.nan)
        for k in range(1, K + 1):
            ok = starts + k < len(z)
            e_pers[ok, k - 1] = rms(z[starts[ok]] - z[starts[ok] + k])
        pers_runs.append(run_curve(e_pers))
        per_seed = []
        for model in models.values():
            P = rollout(model, z, starts)
            e = np.full((len(starts), K), np.nan)
            for k in range(1, K + 1):
                ok = starts + k < len(z)
                e[ok, k - 1] = rms(P[ok, k - 1] - z[starts[ok] + k])
            per_seed.append(run_curve(e))
        # Seed-average per run (as in notebook Section 10)
        twin_runs.append(np.nanmean(np.stack(per_seed), axis=0))
    twin_curve = np.nanmean(np.stack(twin_runs), axis=0)
    pers_curve = np.nanmean(np.stack(pers_runs), axis=0)
    for k in range(1, K + 1):
        rows.append({"type": t, "k": k, "twin": twin_curve[k - 1], "persistence": pers_curve[k - 1]})
    print(f"{t}: {len(twin_runs)} runs")

curves = pd.DataFrame(rows)
curves.to_csv(UPDATE2 / "outputs/memo_type_curves.csv", index=False)

# Check against the notebook's bootstrap table (same seed-averaged curves)
boot = pd.read_csv(UPDATE2 / "outputs/test_bootstrap.csv")
boot = boot[boot["model"] == "K10 long"].set_index("type")
worst = 0.0
for t in TYPES:
    for k in (1, 10, 30):
        c = curves[(curves["type"] == t) & (curves["k"] == k)].iloc[0]
        worst = max(worst, abs(c["twin"] - boot.loc[t, f"E({k})"]), abs(c["persistence"] - boot.loc[t, f"persistence E({k})"]))
print(f"largest difference from notebook Section 10 (E(1), E(10), E(30), twin and persistence): {worst:.2e}")
assert worst < 1e-4, "does not match the notebook"
