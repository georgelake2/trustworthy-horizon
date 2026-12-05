# Lab Computer Run: Requirements for Final_Update.ipynb

Purpose: run one Jupyter notebook headless on the lab GPU machine (virginia). It trains about 34 small LSTM models with PyTorch and writes results to disk. **Expected runtime: about 6 to 8 hours** on an RTX 4070 (estimate; the notebook prints actual times). Nothing needs network access once setup is done. Same setup as the Update 2 run (`Update 2/Lab_Run_Requirements.md`); only the notebook, inputs and runtime differ.

## 1. Hardware

| Item | Need |
|---|---|
| GPU | NVIDIA, CUDA-capable, **at least 4 GB free VRAM** (K = 20 training uses more than Update 2; batch stays 512) |
| System RAM | 16 GB or more |
| Disk | About 1 GB free (605 MB data, plus about 60 MB of models and outputs) |
| Exclusive use | Yes. **Stop Ollama first** (`sudo systemctl stop ollama`) and **restart it afterwards** (`sudo systemctl start ollama`) |

## 2. Software

Same environment as the Update 2 run. Tested here with Python 3.14, torch 2.13.0+cu130, numpy 2.5.2, pandas 3.0.5, matplotlib 3.11.1, nbconvert 7.17.1, nbclient 0.11.0. Close versions are fine; torch must be a CUDA build that matches the driver. Also `git` and `tmux`.

```
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

## 3. Files

### 3a. Project repo

Repo: `https://github.com/georgelake2/trustworthy-horizon` (private). **Pull first** (`git pull`); discard any old local changes in `Update 2/` on virginia before pulling. Layout the notebook needs (relative paths):

```
<project root>/
  Update 1/outputs/provisional_split_v1.csv, norm_stats_v1.csv
  Proposal/outputs/models/E0 baseline_seed{42,1,2}.pt
  Proposal/outputs/normal_operation_h_eps.csv
  Update 2/outputs/models/E0 baseline_seed{3,4}.pt
  Update 2/outputs/validation_by_seed.csv, normal_h_eps_k10_long.csv
  derived_data/variable_power_csv/NORM_*.csv   (4 ramps)
  Final Update/Final_Update.ipynb              (the notebook to run)
```

### 3b. Dataset (NPPAD)

`Operation_csv_data/` and `README.md` at `~/data/NuclearPowerPlantAccidentData/` (commit `a8d54ed`), as for Update 2. Already on virginia from the Update 2 run.

## 4. Run

From `Final Update/`, inside tmux:

```
sudo systemctl stop ollama
tmux new -s final
cd "<project root>/Final Update"
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 Final_Update.ipynb 2>&1 | tee run.log; echo "EXIT $?" >> run.log
```

- Every finished model is saved to `Final Update/outputs/models/` as `W{W}_K{K}_seed{s}.pt` (split v1) or `v2_*` (held-out split). If the run stops, rerun the same command: saved models are reused. **Do not set `RETRAIN = True`.** Do not set `FINAL_UPDATE_SMOKE`.
- **Order and progress** (`ls "Final Update/outputs"`): 18 window-sweep histories (`history_W{1,5,10,15,20,30}_K10_seed{42,1,2}.csv`), then the K sweep (`history_W{chosen}_K{5,20}_seed*.csv`, 6 files), then the final configuration's extra seeds 3 and 4, then the held-out split (`history_v2_*`, 10 files). After training, the evaluation sections take a while longer; the run ends with `EXIT 0` in `run.log`.
- **The notebook chooses W and K itself** with a fixed rule on validation (Sections 6 and 8). No input is needed mid-run.

## 5. Return to George

Copy the whole `Final Update/` folder back: the executed `Final_Update.ipynb`, `outputs/` (CSVs and `models/`), `figures/`, `run.log`. Then restart Ollama.

## 6. Checklist

- [ ] Ollama stopped; GPU free (`nvidia-smi`)
- [ ] Repo pulled; files in 3a present
- [ ] Run started in tmux
- [ ] `run.log` ends with `EXIT 0`
- [ ] `Final Update/` returned
- [ ] Ollama restarted
