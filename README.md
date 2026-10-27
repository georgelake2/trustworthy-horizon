# The Trustworthy Horizon

**How far can a neural-network digital twin of a nuclear plant see?**

CS 5533 Applied Neural Networks (Fall 2026) semester project, George Lake.

An LSTM digital twin of a pressurized water reactor (PWR) plant predicts all 96 plant variables one step
(10 s) ahead. It is then run recursively on its own predictions, and the project measures how long it
stays accurate (error E(k) vs. horizon k, skill horizon against persistence, and the error-limit horizon
H_ε), for plant faults and for normal operation.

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
| `Update 1/BaselineAndFirstModel.ipynb` | Run-level split, normalization, persistence and linear baselines, first LSTM twin, rollout pilot | `Update 1/outputs/` |
| `Proposal/Horizon_Analysis.ipynb` | Fault onset check, rollout by start point, skill horizon, H_ε sweep | `Proposal/outputs/`, `Proposal/figures/` |
| `Proposal/Model_Experiments.ipynb` | One-change-at-a-time experiments (log scaling, rollout training K = 2/5/10), 3 seeds, one final test check | `Proposal/outputs/models/` and tables |
| `Proposal/Normal_Operation.ipynb` | Normal power ramps: twins vs. persistence to 30 min, leave-one-ramp-out fine-tuning with a control | `Proposal/outputs/normal_operation_*` |

Each notebook reads the outputs of the earlier ones (split, normalization statistics, trained models),
which are committed here so any notebook can be rerun on its own.

## Environment

- Python 3.14; key packages: torch 2.13.0, numpy 2.5.2, pandas 3.0.5, matplotlib 3.11.1, scipy 1.18.1,
  scikit-learn 1.9.0, jupyter 1.1.1.
- `requirements-laptop-cpu.txt`: full `pip freeze` from the Windows laptop (CPU-only torch). The GPU
  machine uses torch 2.13.0+cu130 on an NVIDIA RTX 4070 (12 GB).
- Runtimes on the RTX 4070: `Model_Experiments` about 1 h; `Normal_Operation` about 10 to 15 min
  (about 2.3 h on a 4-thread laptop CPU).

## Reproducibility notes

- Splits are by whole run (never by time step), interleaved 60/20/20 by severity within each fault type;
  the split is saved in `Update 1/outputs/provisional_split_v1.csv`.
- Normalization statistics come from the training split only (`Update 1/outputs/norm_stats_v1.csv`).
- Seeds are set in each notebook; experiment results record the seed.

## Status

Research proposal stage (October 2026). Code will move from notebooks into a shared module as it
stabilizes.
