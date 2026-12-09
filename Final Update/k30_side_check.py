# Side check (2026-12-06): does K = 30 help, and what does it cost in early accuracy?
# Trains W = 5, K = 30 (seeds 42, 1, 2) with the Final Update notebook's own code and recipe,
# then compares per-step error with the existing K = 10 and K = 20 models.
# Not part of the W/K selection; the final model stays W = 5, K = 20.
# Run from "Final Update/" after the notebook has been executed (it reuses outputs/models/).
import json
import time

import pandas as pd

# Run the notebook's setup, data, evaluation and training-tool cells (stop after score_configs is defined)
nb = json.load(open("Final_Update.ipynb"))
g = {"display": lambda *a, **k: None}
for cell in nb["cells"]:
    if cell["cell_type"] != "code":
        continue
    src = "".join(cell["source"])
    exec(src, g)
    if "def score_configs" in src:
        break

# Train K = 30 (saved models are reused, so a rerun resumes after the last finished seed)
SEEDS = [42, 1, 2]
t0 = time.time()
for seed in SEEDS:
    g["train_or_load"](5, 30, [seed])
    print(f"K=30 seed {seed} done, {(time.time() - t0) / 60:.1f} min so far", flush=True)

# Load the existing K = 10 and K = 20 sweep models for the comparison
for K in (10, 20):
    g["train_or_load"](5, K, SEEDS)

# Per-step error (starts in the first 3 minutes), seed mean, on validation and test
configs = [(5, K, s) for K in (10, 20, 30) for s in SEEDS]
for name, keys in (("validation", g["val_keys"]), ("test", g["test_keys"])):
    table, curves = g["score_configs"](configs, keys)
    cols = {f"K={K}": pd.concat([curves[(5, K, s)]["twin"] for s in SEEDS], axis=1).mean(axis=1) for K in (10, 20, 30)}
    cols["persistence"] = curves[configs[0]]["persistence"]
    df = pd.DataFrame(cols)
    df.to_csv(g["OUT_DIR"] / f"k30_side_check_curves_{name}.csv")
    table.to_csv(g["OUT_DIR"] / f"k30_side_check_{name}.csv", index=False)
    print(f"== {name}: E(k) at 10 s, 30 s, 1, 2, 3, 5 min")
    print(df.loc[[1, 3, 6, 12, 18, 30]].round(3).to_string())
    print(table.groupby("K")[["val rollout score", "minutes", "epochs"]].mean().round(4).to_string())
