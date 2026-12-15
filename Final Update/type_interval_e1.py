"""Per-fault-type two-level bootstrap of the final twin's E(1) and E(30) (for the per-type figure).
Same draws as the per-type block of two_level_bootstrap.py (rng seed 5 per type), so E(30) intervals match
outputs_bootstrap/test_by_type_two_level.csv. No training. Run from "Final Update/" with the cs5533 venv.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

nb = json.load(open("Final_Update.ipynb"))
g = {"display": lambda *a, **k: None}
for cell in nb["cells"]:
    if cell["cell_type"] != "code":
        continue
    src = "".join(cell["source"])
    if src.startswith("import os") or src.startswith("split_v1 =") or src.startswith("K_EVAL = 60"):
        exec(src, g)
z1, test_keys = g["z1"], g["test_keys"]
FIRST_3_MIN, per_run, evaluate = g["FIRST_3_MIN"], g["per_run"], g["evaluate"]
SEEDS, N_BOOT, K = [42, 1, 2, 3, 4], 2000, 60

series = {k: z1[k] for k in test_keys}
base = g["baseline_table"](series, K)
roll, pers = [], None
for s in SEEDS:
    errs = evaluate(g["load_twin"](Path(f"outputs/models/W5_K20_seed{s}.pt"), 5), series, base, K)
    roll.append(per_run(errs, FIRST_3_MIN, test_keys, "twin")[0])
    if pers is None:
        pers = per_run(errs, FIRST_3_MIN, test_keys, "persistence")[0]
final = np.stack(roll)
run_type = np.array([k[0] for k in test_keys])

rows = []
for t in np.unique(run_type):
    sel = run_type == t
    rng = np.random.default_rng(5)
    f, p = final[:, sel], pers[sel]
    vals = []
    for _ in range(N_BOOT):
        r = rng.choice(np.arange(sel.sum()), size=sel.sum())
        s = rng.integers(0, len(SEEDS), size=len(SEEDS))
        fm = np.nanmean(f[s][:, r], axis=(0, 1))
        vals.append((fm[0], fm[29]))
    vals = np.array(vals)
    fm, pm = np.nanmean(f, axis=(0, 1)), np.nanmean(p, axis=0)
    rows.append({"type": t, "runs": int(sel.sum()),
                 "E(1)": fm[0], "E(1) lo": np.percentile(vals[:, 0], 2.5), "E(1) hi": np.percentile(vals[:, 0], 97.5),
                 "E(30)": fm[29], "E(30) lo": np.percentile(vals[:, 1], 2.5), "E(30) hi": np.percentile(vals[:, 1], 97.5),
                 "persistence E(1)": pm[0], "persistence E(30)": pm[29]})
out = pd.DataFrame(rows)
out.to_csv("outputs_bootstrap/test_by_type_E1_E30_two_level.csv", index=False)
print(out.round(4).to_string())
