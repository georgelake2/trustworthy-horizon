# The Trustworthy Horizon

**How far can a neural-network digital twin of a nuclear plant see?**

CS 5533 Applied Neural Networks (Fall 2026) semester project, George Lake.

An LSTM digital twin of a pressurized water reactor (PWR) plant predicts all 96 plant variables one step
(10 s) ahead. It is then run recursively on its own predictions, and the project measures how long it
stays accurate: error E(k) vs. horizon k, the skill horizon against persistence, the error-limit horizon
H_ε, and (RQ2) how long operator variables stay within physical tolerances. Faults are the main case;
normal operation is a side study.

**Final model:** one LSTM layer (128 units), residual output, input window W = 5 steps, trained on its own
K = 20-step rollouts, stopped on a validation rollout score. On the test faults it beats persistence for
the full 5-minute window on every seed (E(30) 0.115 [0.100, 0.132] vs 0.590). Results:
`Final Update/Final_Update_Results.md`.

## Data

- **NPPAD** (Nuclear Power Plant Accident Data), Qi et al. 2022, *Scientific Data* 9, 766,
  https://doi.org/10.1038/s41597-022-01879-1.
  Repository: https://github.com/thu-inet/NuclearPowerPlantAccidentData, **commit `a8d54ed`**.
  Public, fully simulated (PCTRAN), no registration.
- The raw dataset is **not** included. Clone it to `~/data/NuclearPowerPlantAccidentData` and check out
  commit `a8d54ed`:
  ```
  git clone https://github.com/thu-inet/NuclearPowerPlantAccidentData ~/data/NuclearPowerPlantAccidentData
  git -C ~/data/NuclearPowerPlantAccidentData checkout a8d54ed
  ```
- `derived_data/variable_power_csv/`: the 12 `Variable_Power_Data` scenarios (normal power ramps and
  faults during ramps), which NPPAD ships only as Access `.mdb` files, exported to CSV with mdbtools.
  See `derived_data/README.md`.

## Notebooks (run in this order)

| Notebook | What it does | Writes |
|---|---|---|
| `Update 1/Data_Exploration.ipynb` | Dataset contents, integrity checks, variable activity, sample trajectories | (figures inline) |
| `Update 1/Digital_Twin_Foundations.ipynb` | How PCTRAN represents the plant: loop lumping, the Normal run, duplicate runs | (inline) |
| `Update 1/BaselineAndFirstModel.ipynb` | Run-level split v1, normalization, persistence and linear baselines, first LSTM twin, rollout pilot | `Update 1/outputs/` |
| `Proposal/Horizon_Analysis.ipynb` | Fault onset check, rollout by start point, skill horizon, H_ε sweep | `Proposal/outputs/`, `Proposal/figures/` |
| `Proposal/Model_Experiments.ipynb` | One-change-at-a-time experiments (log scaling, rollout training K = 2/5/10), 3 seeds, one-step baseline E0 | `Proposal/outputs/models/` and tables |
| `Proposal/Normal_Operation.ipynb` | Normal power ramps: twins vs. persistence to 30 min, leave-one-ramp-out fine-tuning with a control | `Proposal/outputs/normal_operation_*` |
| `Update 2/Update2_Evidence.ipynb` | 5 seeds, rollout-score stopping, bootstrap intervals, per-type results, error analysis, event timing | `Update 2/outputs/`, `Update 2/figures/` |
| `Final Update/Final_Update.ipynb` | Window sweep (W), rollout length (K), final configuration to 5 seeds, held-out severity split v2, RQ2 tolerances, paper figures F1 to F8 | `Final Update/outputs/`, `Final Update/figures/` |
| `Final Update/k30_side_check.py` | K = 30 side check (not part of the selection); run after the notebook from `Final Update/` | `Final Update/outputs/k30_side_check_*.csv` |

Each notebook reads the outputs of the earlier ones (split, normalization statistics, trained models),
which are committed here, so any notebook can be rerun on its own. Saved models are reused, so a rerun
only rescores; it does not retrain unless `RETRAIN = True`.

## Reproducing the central results

Run from inside `Final Update/`:

```
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 Final_Update.ipynb
python k30_side_check.py
```

With the committed models this only rescores (much faster; not timed). Training all models from
scratch took 6.7 h on the RTX 4070, plus about 1.7 h for the K = 30 side
check. `FINAL_UPDATE_SMOKE=1` runs a 2-epoch smoke test into a separate folder.

| Result | Notebook section | Output |
|---|---|---|
| Window sweep (W) | 5, 6 | `exp1_*.csv`, figure F3 |
| Rollout length (K), incl. K = 30 side check | 7, 7.1 | `exp2_*.csv`, `k30_side_check_*.csv`, figure F4 |
| Final configuration | 8 | `final_configuration.csv` |
| Test headline, bootstrap, per type, overtake | 9.1 to 9.4 | `final_test_*.csv`, figure F2 |
| Rollout vs. teacher-forced (RQ1) | 9.5 | `final_curve_test_first3_methods.csv`, figure F1 |
| Trip and HPI timing | 9.6 | `final_event_timing*.csv` |
| Per-variable error, loop consistency, examples | 9.7 to 9.9 | `final_per_variable_*.csv`, `final_loop_ratio_consistency.csv`, figure F7 |
| Held-out severities | 10 | `split_v2_heldout.csv`, `norm_stats_v2.csv`, `heldout_*.csv`, figure F5 |
| RQ2 tolerance horizons | 11 | `rq2_*.csv`, figure F8 |
| Normal ramps | 12 | `normal_*.csv`, figure F6 |
| Headline numbers | 14 | `final_summary.csv` |

All outputs are in `Final Update/outputs/`; figures (PNG 300 dpi and PDF) in `Final Update/figures/`.

## Environment

- Python 3.14. `requirements.txt` pins the packages the notebooks import (torch 2.15.0, numpy 2.5.4,
  pandas 3.1.1, matplotlib 3.11.2, nbconvert 7.17.2), from the machine that ran the Final Update.
  Full freeze: `Final Update/requirements-virginia-freeze.txt`. The desktop uses torch 2.13.0; the
  saved models load in both.
- `requirements-laptop-cpu.txt`: older full `pip freeze` from the Windows laptop (CPU-only torch).
- Hardware: NVIDIA RTX 4070 (12 GB) for training. More than 4 GB of free VRAM is needed for K = 20.

## Reproducibility notes

- Splits are by whole run (never by time step). Split v1 interleaves 60/20/20 by severity within each
  fault type (`Update 1/outputs/provisional_split_v1.csv`). Split v2 holds out the top 20% of |severity|
  in each graded type (`Final Update/outputs/split_v2_heldout.csv`).
- Normalization statistics come from the training split only (`Update 1/outputs/norm_stats_v1.csv`,
  `Final Update/outputs/norm_stats_v2.csv`).
- Seeds: sweeps use 42, 1, 2; final models use 42, 1, 2, 3, 4. Every model file and training history
  records its W, K and seed (`outputs/models/W{W}_K{K}_seed{s}.pt`, `outputs/history_*.csv`).

## Status

Experiments finished (December 2026). Final paper in progress.
