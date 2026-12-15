"""Inference time of a 30-step (5-minute) forecast: final twin rolled out 30 times vs the direct 30-step model.
Run from inside "Final Update/" with the cs5533 venv after direct_baseline.py:  python time_rollout.py
Median of 200 repeats after 20 warm-up calls; batch 1 (one plant state) and batch 1024; CPU and GPU.
"""
import platform
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn

from direct_model import DirectTwin


class LSTMTwin(nn.Module):
    # Same as the notebook's LSTMTwin
    def __init__(self, W, n_vars=96, hidden=128):
        super().__init__()
        self.W = W
        self.lstm = nn.LSTM(n_vars, hidden, batch_first=True)
        self.head = nn.Linear(hidden, n_vars)

    def forward(self, window):
        out, _ = self.lstm(window)
        return window[:, -1, :] + self.head(out[:, -1, :])


@torch.no_grad()
def rollout30(model, window):
    for _ in range(30):
        nxt = model(window)
        window = torch.cat([window[:, 1:], nxt[:, None, :]], dim=1)
    return window


rows = []
torch.set_num_threads(torch.get_num_threads())
for dev in ["cpu"] + (["cuda"] if torch.cuda.is_available() else []):
    twin = LSTMTwin(5)
    twin.load_state_dict(torch.load("outputs/models/W5_K20_seed42.pt", map_location="cpu"))
    direct = DirectTwin(5)
    direct.load_state_dict(torch.load("outputs_direct/models/direct_W5_H30_seed42.pt", map_location="cpu"))
    twin, direct = twin.to(dev).eval(), direct.to(dev).eval()
    for batch in (1, 1024):
        x = torch.randn(batch, 5, 96, device=dev)
        for name, fn in (("twin, 30-step rollout", lambda: rollout30(twin, x)),
                         ("direct, one pass", lambda: direct(x))):
            with torch.no_grad():
                for _ in range(20):
                    fn()
                times = []
                for _ in range(200):
                    if dev == "cuda":
                        torch.cuda.synchronize()
                    t0 = time.perf_counter()
                    fn()
                    if dev == "cuda":
                        torch.cuda.synchronize()
                    times.append(time.perf_counter() - t0)
            rows.append({"device": dev, "batch": batch, "model": name, "median ms": 1000 * np.median(times),
                         "p95 ms": 1000 * np.percentile(times, 95)})
info = {"cpu": platform.processor() or platform.machine(), "threads": torch.get_num_threads(),
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none", "torch": torch.__version__}
df = pd.DataFrame(rows)
Path("outputs_direct").mkdir(exist_ok=True)
df.to_csv("outputs_direct/timing.csv", index=False)
print(info)
print(df.round(3).to_string())
