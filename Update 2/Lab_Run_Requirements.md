# Lab Computer Run: Requirements for Update2_Evidence.ipynb

Purpose: run one Jupyter notebook headless on the lab GPU machine. It trains small LSTM models with PyTorch and writes results to disk. Expected runtime is 4 to 8 hours on a mid-range GPU. Nothing needs network access once setup is done.

## 1. Hardware

| Item | Need |
|---|---|
| GPU | NVIDIA, CUDA-capable, **at least 4 GB free VRAM** (peak use about 3 GB) |
| System RAM | 16 GB or more (the run holds about 2 to 4 GB of arrays) |
| Disk | About 1 GB free (605 MB data, plus outputs and models, about 50 MB) |
| Exclusive use | Preferred. Another GPU job slows the run and can cause out-of-memory errors |

**Please report back:** GPU model, VRAM, driver version and CUDA version (`nvidia-smi`), OS, whether the GPU is shared, and any limits on long-running jobs.

## 2. Software

Python environment (venv or conda). Versions the notebook was tested with; close versions are fine:

| Package | Tested version |
|---|---|
| Python | 3.14 (3.11 or newer should work) |
| torch | 2.13.0, a **CUDA build that matches the machine's driver** |
| numpy | 2.5 |
| pandas | 3.0 |
| matplotlib | 3.11 |
| jupyter (nbconvert, nbclient, nbformat, ipykernel) | nbconvert 7.17, nbclient 0.11 |

Also needed: `git` (to clone the project repo), and `tmux` or `screen` (so the run survives a dropped remote session).

Check that the GPU works from the environment:

```
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

This must print `True` and the GPU name.

## 3. Files

### 3a. Project code and inputs (private GitHub repo)

Repo: `https://github.com/georgelake2/trustworthy-horizon` (private; George must grant access or supply a token or deploy key).

The notebook uses relative paths, so the folder layout must be:

```
<project root>/
  Update 1/outputs/provisional_split_v1.csv
  Update 1/outputs/norm_stats_v1.csv
  Proposal/outputs/models/            (E0 baseline_seed{42,1,2}.pt, E4 rollout training K=10_seed{42,1,2}.pt,
                                       normal_control_faults_only.pt)
  derived_data/variable_power_csv/    (NORM_80_to_100.csv, NORM_100_to_80.csv, NORM_70_to_90.csv, NORM_90_to_70.csv)
  Update 2/Update2_Evidence.ipynb     (the notebook to run)
```

All of these, including `Update 2/Update2_Evidence.ipynb`, are in the repo's `main` branch (added 2026-11-15). Confirm they are present after cloning.

### 3b. Dataset (public, NPPAD)

Only part of the dataset is needed, about 605 MB:

- `Operation_csv_data/` (all subfolders)
- `README.md` (the notebook reads variable names from its table)

Source: the public NPPAD GitHub repository (the 17 GB full clone is not needed). Use commit `a8d54ed0ed2c037bd39938d51f46c8f0df94b002`. Alternatively, George can copy the two items from his desktop.

The notebook expects the data at:

```
~/data/NuclearPowerPlantAccidentData/Operation_csv_data/
~/data/NuclearPowerPlantAccidentData/README.md
```

If it must live elsewhere, change `REPO_DIR` in the notebook's first code cell. Without the `.git` folder, the notebook prints a blank commit hash; that is harmless.

## 4. Run

From the `Update 2/` folder, inside tmux:

```
tmux new -s update2
cd "<project root>/Update 2"
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 Update2_Evidence.ipynb 2>&1 | tee run.log
```

Detach with Ctrl+B then D; reattach with `tmux attach -t update2`.

- Each finished model is saved to `Update 2/outputs/models/`. If the run stops, rerunning the same command reuses saved models and continues. **Do not set `RETRAIN = True`.**
- Progress: `ls "Update 2/outputs"` shows `history_K10 long_seed*.csv` files as seeds finish (5 expected), then `history_E0 baseline_seed3.csv` and `seed4.csv`.

## 5. Return to George

Copy the whole `Update 2/` folder back after the run:

- `Update2_Evidence.ipynb` (executed, with outputs)
- `outputs/` (CSVs and `models/`)
- `figures/` (PNGs)
- `run.log`

## 6. Checklist

- [ ] GPU details and job limits reported (Section 1)
- [ ] Python environment built; `torch.cuda.is_available()` is True
- [ ] Repo cloned and the files in 3a present (notebook added if missing)
- [ ] NPPAD `Operation_csv_data/` and `README.md` at the expected path
- [ ] Run started in tmux
- [ ] `Update 2/` folder returned
