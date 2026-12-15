"""Direct multi-step baseline (revision plan Part B item 2).

Same encoder as the final twin (one-layer LSTM, 128 units, W = 5, padded inputs), but a single linear head that
outputs all 30 future states at once (as changes from the last state), so it is never fed its own predictions.
Trained on split v1 with the final twin's recipe: Adam 1e-3, batch 512, MSE averaged over the 30 target steps,
stopped on the validation score (mean validation E(k), k = 1..30, first-3-minute starts), patience 20, cap 300.
5 seeds. Then scored on the 201 test runs like the twin (first-3-minute starts, k = 1..30).

Run from inside "Final Update/" with the cs5533 venv:  python direct_baseline.py
Models, histories and scores go to outputs_direct/ ; nothing in outputs/ is changed.
"""
import json
import time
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
    if src.startswith("import os") or src.startswith("split_v1 =") or src.startswith("K_EVAL = 60") \
            or src.startswith("def make_windows"):
        exec(src, g)
assert "make_windows" in g and "val_rollout_set" in g

OUT = Path("outputs_direct")
(OUT / "models").mkdir(parents=True, exist_ok=True)
DEVICE, PAD, rms = g["DEVICE"], g["PAD"], g["rms"]
z1, train_keys, val_keys, test_keys = g["z1"], g["train_keys"], g["val_keys"], g["test_keys"]
H = 30
W = 5
SEEDS = [42, 1, 2, 3, 4]


class DirectTwin(nn.Module):
    def __init__(self, W, n_vars=96, hidden=128, horizon=H):
        super().__init__()
        self.W, self.n_vars, self.horizon = W, n_vars, horizon
        self.lstm = nn.LSTM(n_vars, hidden, batch_first=True)
        self.head = nn.Linear(hidden, horizon * n_vars)

    def forward(self, window):
        out, _ = self.lstm(window)
        # All 30 future states at once = last state + predicted change for each step ahead
        delta = self.head(out[:, -1, :]).view(-1, self.horizon, self.n_vars)
        return window[:, -1:, :] + delta


@torch.no_grad()
def val_score(model, vset):
    # Same score as the twin's validation rollout score, on the direct predictions
    model.eval()
    window_all, target, run = vset
    preds = np.concatenate([model(window_all[b:b + 2048]).cpu().numpy() for b in range(0, len(window_all), 2048)])
    e = rms(preds - target)
    return float(pd.DataFrame(e).groupby(run).mean().mean().mean())


def train_direct(seed, max_epochs=300, patience=20):
    flat_tr, offs_tr = g["make_windows"](z1, train_keys, W, H)
    vset = g["val_rollout_set"](z1, val_keys, W)
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = DirectTwin(W).to(DEVICE)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.MSELoss()
    best, best_state, since_best, history = float("inf"), None, 0, []
    start = time.perf_counter()
    for epoch in range(1, max_epochs + 1):
        model.train()
        order = torch.randperm(len(offs_tr), device=DEVICE)
        running = torch.zeros((), device=DEVICE)
        for b in range(0, len(order), 512):
            idx = order[b:b + 512]
            window, target = g["cut"](flat_tr, offs_tr[idx], W, H)
            loss = loss_fn(model(window), target)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            running += loss.detach() * len(idx)
        score = val_score(model, vset)
        history.append({"epoch": epoch, "train_loss": running.item() / len(offs_tr), "val_direct": score,
                        "elapsed_s": round(time.perf_counter() - start, 1), "train_windows": len(offs_tr)})
        if epoch % 10 == 1:
            print(f"seed {seed} epoch {epoch}: val {score:.4f}, {time.perf_counter() - start:.0f} s", flush=True)
        if score < best:
            best, since_best = score, 0
            best_state = {n: p.clone() for n, p in model.state_dict().items()}
        else:
            since_best += 1
            if since_best >= patience:
                break
    model.load_state_dict(best_state)
    return model.eval(), pd.DataFrame(history)


@torch.no_grad()
def test_curves(model):
    # Runs x 30: each test run's E(k) averaged over its first-3-minute starts
    rows = []
    for key in test_keys:
        z = z1[key]
        starts = np.arange(PAD, len(z) - 1)
        starts = starts[g["FIRST_3_MIN"](starts)]
        window = torch.tensor(np.stack([z[s - W + 1:s + 1] for s in starts]), device=DEVICE)
        P = model(window).cpu().numpy()
        e = np.full((len(starts), H), np.nan, dtype="float32")
        for k in range(1, H + 1):
            ok = starts + k < len(z)
            e[ok, k - 1] = rms(P[ok, k - 1] - z[starts[ok] + k])
        rows.append(np.nanmean(e, axis=0))
    return np.array(rows)


summary = []
for seed in SEEDS:
    path, hist_path = OUT / "models" / f"direct_W5_H30_seed{seed}.pt", OUT / f"history_direct_seed{seed}.csv"
    if path.exists() and hist_path.exists():
        model = DirectTwin(W).to(DEVICE)
        model.load_state_dict(torch.load(path, map_location=DEVICE))
        model.eval()
        hist = pd.read_csv(hist_path)
    else:
        model, hist = train_direct(seed)
        torch.save(model.state_dict(), path)
        hist.to_csv(hist_path, index=False)
    best = hist.loc[hist["val_direct"].idxmin()]
    curves = test_curves(model)
    np.save(OUT / f"test_run_curves_direct_seed{seed}.npy", curves)
    m = curves.mean(axis=0)
    summary.append({"seed": seed, "epochs": len(hist), "best epoch": int(best["epoch"]), "val score": best["val_direct"],
                    "minutes": hist["elapsed_s"].iloc[-1] / 60, "train windows": int(hist["train_windows"].iloc[0]),
                    "test E(1)": m[0], "test E(10)": m[9], "test E(30)": m[29]})
    print(summary[-1], flush=True)
pd.DataFrame(summary).to_csv(OUT / "direct_summary.csv", index=False)
print(pd.DataFrame(summary).round(4).to_string())
