"""Prepare a rerun of Final_Update.ipynb in which the one-step-trained twin (E0) uses the same
stopping rule as the final twin (validation rollout score, patience 20, cap 300 epochs).

Run from inside "Final Update/":   python prepare_e0_matched.py
Then:  jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 \
           Final_Update_E0matched.ipynb --output Final_Update_E0matched.ipynb

Nothing in outputs/ or figures/ is changed. All results go to E0_matched_run/.
Existing models and histories are copied there so only the new E0 models (split v1 and v2,
5 seeds each) are trained; everything else is reloaded and rescored.
"""
import json, shutil
from pathlib import Path

here = Path(".")
assert (here / "Final_Update.ipynb").exists(), "run this from inside 'Final Update/'"
run = here / "E0_matched_run"
(run / "outputs" / "models").mkdir(parents=True, exist_ok=True)
(run / "figures").mkdir(parents=True, exist_ok=True)

for f in (here / "outputs").glob("*.csv"):
    shutil.copy2(f, run / "outputs" / f.name)
for f in (here / "outputs" / "models").glob("*.pt"):
    shutil.copy2(f, run / "outputs" / "models" / f.name)

nb = json.load(open(here / "Final_Update.ipynb"))
patches = [
    ('ROOT = Path(os.environ.get("FINAL_UPDATE_SMOKE_DIR", "smoke_test")) if SMOKE else Path(".")',
     'ROOT = Path(os.environ.get("FINAL_UPDATE_SMOKE_DIR", "smoke_test")) if SMOKE else Path("E0_matched_run")'),
    ('get_twin(f"E0_W{FINAL_W}_K1", FINAL_W, 1, seed, "one-step", E0_EPOCHS, E0_PATIENCE)',
     'get_twin(f"E0r_W{FINAL_W}_K1", FINAL_W, 1, seed, "rollout", MAX_EPOCHS, PATIENCE)'),
    ('f"v2_E0_W{FINAL_W}_K1", FINAL_W, 1, seed, "one-step", E0_EPOCHS, E0_PATIENCE,',
     'f"v2_E0r_W{FINAL_W}_K1", FINAL_W, 1, seed, "rollout", MAX_EPOCHS, PATIENCE,'),
]
done = [0] * len(patches)
for cell in nb["cells"]:
    if cell["cell_type"] != "code":
        continue
    src = "".join(cell["source"])
    for i, (a, b) in enumerate(patches):
        if a in src:
            src = src.replace(a, b)
            done[i] += 1
    cell["source"] = src
    cell["outputs"], cell["execution_count"] = [], None
assert done == [1, 1, 1], f"patch counts {done}"
nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {}, "source":
    "# Final Update rerun: E0 with matched stopping\n\nCopy of Final_Update.ipynb. Only change: the one-step-trained "
    "twin (E0, split v1 and v2) is stopped on the validation rollout score with patience 20 and at most 300 epochs, "
    "the same rule as the final twin. Model names E0r_W5_K1 and v2_E0r_W5_K1. All outputs in E0_matched_run/."})
json.dump(nb, open(here / "Final_Update_E0matched.ipynb", "w"), indent=1)
print("Wrote Final_Update_E0matched.ipynb; copied", len(list((run / "outputs").glob("*.csv"))), "CSVs and",
      len(list((run / "outputs" / "models").glob("*.pt"))), "models to", run)
