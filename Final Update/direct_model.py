"""Direct 30-step model shared by direct_baseline.py, two_level_bootstrap.py and time_rollout.py."""
import numpy as np
import torch
import torch.nn as nn

H = 30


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
def direct_errors(model, g, keys):
    # Runs x 30: each run's E(k) averaged over its first-3-minute starts (g = the notebook namespace)
    z1, PAD, rms, W = g["z1"], g["PAD"], g["rms"], model.W
    rows = []
    for key in keys:
        z = z1[key]
        starts = np.arange(PAD, len(z) - 1)
        starts = starts[g["FIRST_3_MIN"](starts)]
        window = torch.tensor(np.stack([z[s - W + 1:s + 1] for s in starts]), device=g["DEVICE"])
        P = model(window).cpu().numpy()
        e = np.full((len(starts), H), np.nan, dtype="float32")
        for k in range(1, H + 1):
            ok = starts + k < len(z)
            e[ok, k - 1] = rms(P[ok, k - 1] - z[starts[ok] + k])
        rows.append(np.nanmean(e, axis=0))
    return np.array(rows)
