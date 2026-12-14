# Final Update addendum: E0 with matched stopping

Date: 2026-12-14. This is a companion to Final_Update_Results.md, and every number here comes from `Final Update/E0_matched_run/outputs/`.

## What changed

In the original run (Final_Update_Results.md, Sec. 9), the one-step-trained twin (E0) used a different stopping rule from the final twin:

| Model | Stopped on | Patience | Epoch cap |
|---|---|---|---|
| E0 (original run) | one-step validation loss | 10 | 150 |
| Final twin (W = 5, K = 20) | validation rollout score | 20 | 300 |

So the two models differed in more than the training objective.

In this rerun, E0 uses the final twin's rule: it is stopped on the validation rollout score with patience 20 and at most 300 epochs. This applies on split v1 and on split v2, with 5 seeds each. The new model names are `E0r_W5_K1` and `v2_E0r_W5_K1`. Nothing else changed.

## How it was run

- **Script.** `Final Update/prepare_e0_matched.py` copies the notebook to `Final_Update_E0matched.ipynb` and makes three patches: the output root, and the stopping rule of the E0 models on v1 and on v2. It also copies all existing outputs and models into `E0_matched_run/`.
- **Execution.** The notebook was executed with nbconvert on the desktop (fedora), on an NVIDIA RTX 5050 with torch 2.13 cu130 in the cs5533 venv. It ran from 19:27 to 19:53 local time on 2026-12-13 with no errors.
- **Training.** Only the 10 new E0 models were trained. Every other model was reloaded and rescored.
- **Original files.** `outputs/` and `figures/` were checksummed before and after the run, and they are unchanged. Nothing was committed.

## Reproduction check of non-E0 results

The rerun rescored every non-E0 model on the RTX 5050. Its results match the original run (RTX 4070) to within 0.1% relative. The largest differences:

| File | Max relative difference |
|---|---|
| final_per_variable_LOCA.csv | 9.1e-4 |
| final_loop_ratio_consistency.csv | 6.1e-4 |
| rq2_share_within_tolerance.csv (strict band) | 4.9e-4 |
| heldout_curves.csv (v2 final twin, band) | 3.3e-4 |
| final_curve_test_first3_methods.csv (final twin, rollout min) | 1.7e-4 |

- `exp1_test_summary.csv` and `exp2_test_summary.csv` are identical in every non-E0 row.
- `rq2_h_tol.csv`, `rq2_h_tol_by_type.csv` and `normal_summary.csv` are identical.
- The side-row proposal E0 (W = 10, unpadded) differs by up to 0.36% on its steady-run E(50). That model is unstable in rollout, so it amplifies small floating-point differences between GPUs. It is not used in the paper.

## E0 training (history_E0r_*.csv, history_v2_E0r_*.csv)

| Split | Seed | Epochs run | Best epoch | Best val rollout score | Val one-step MSE at best epoch | Best val one-step MSE in run | Time (s) |
|---|---|---|---|---|---|---|---|
| v1 | 42 | 24 | 4 | 0.3053 | 0.04688 | 0.03374 | 26 |
| v1 | 1 | 25 | 5 | 0.2952 | 0.04588 | 0.03205 | 27 |
| v1 | 2 | 24 | 4 | 0.3560 | 0.04737 | 0.03314 | 25 |
| v1 | 3 | 23 | 3 | 0.3545 | 0.04834 | 0.03322 | 24 |
| v1 | 4 | 24 | 4 | 0.3306 | 0.04772 | 0.03343 | 25 |
| v2 | 42 | 49 | 29 | 0.3504 | 0.04525 | 0.04386 | 52 |
| v2 | 1 | 28 | 8 | 0.2635 | 0.05149 | 0.04444 | 30 |
| v2 | 2 | 25 | 5 | 0.2760 | 0.05398 | 0.04542 | 27 |
| v2 | 3 | 23 | 3 | 0.2944 | 0.05693 | 0.04507 | 25 |
| v2 | 4 | 24 | 4 | 0.2680 | 0.05497 | 0.04590 | 26 |

The saved weights are from the best-rollout epoch.

Under the original stopping rule (one-step loss), the kept v1 E0 checkpoints were at epochs 56 to 76, with validation rollout scores of 0.834 to 2.820 (history_E0_W5_K1_seed*.csv). One-step loss keeps improving after the rollout score has started to worsen. For comparison, the final twin's best validation rollout scores are 0.084 to 0.091.

One print line in the executed notebook is misleading. The cell 36 print still says "best val one-step ..., val rollout at that epoch". Under the new rule that line no longer describes the saved model, so use this table instead.

## Test results, split v1 (201 runs, first-3-minute starts, 5 seeds)

| Quantity | Final twin (W5, K20) | E0, matched stopping | E0, original run | Persistence | Source |
|---|---|---|---|---|---|
| Skill horizon (cap 30), [95% CI] | 30 [30, 30] | 30 [26, 30] | 6 [5, 6] | | final_test_bootstrap.csv |
| Skill horizon per seed (cap 30) | 30 | 27 to 30 | | | final_test_seed_spread.csv |
| Skill horizon per seed (cap 60) | 60 | 27 to 39 | | | final_test_seed_spread.csv |
| E(1) | 0.121 [0.089, 0.161] | 0.116 [0.077, 0.168] | 0.074 | 0.145 | final_test_bootstrap.csv |
| E(10) | 0.088 [0.075, 0.106] | 0.263 [0.233, 0.296] | 0.670 | 0.415 | final_test_bootstrap.csv |
| E(30) | 0.115 [0.100, 0.132] | 0.545 [0.510, 0.580] | 4.088 | 0.590 | final_test_bootstrap.csv |
| E(30) seed range | 0.109 to 0.118 | 0.476 to 0.622 | 1.66 to 9.02 | | final_test_seed_spread.csv |
| E(30), 41 always-moving variables, seed range | 0.092 to 0.111 | 0.468 to 0.591 | 1.21 to 2.23 | 0.582 | final_test_seed_spread.csv |
| Steady run E(50), seed range | 0.058 to 0.097 | 0.93 to 2.42 | 3.0 to 21.2 | 0.033 | final_test_seed_spread.csv |
| Error floor (teacher-forced) at 100 s / 5 min | 0.050 / 0.046 | 0.049 / 0.046 | 0.044 / 0.045 | | final_curve_test_first3_methods.csv |
| Rollout ÷ floor at 5 min / 10 min | 2.5 / 2.6 | 11.8 / 16.6 | 91.3 / 190.8 | | final_curve_test_first3_methods.csv |
| Overtake step, all faults | 1 | never within 60 steps (all seeds) | | | final_test_overtake_by_type_and_seed.csv |

- **Ratio of 5-minute errors.** E0 over the final twin is 0.545 / 0.115 = 4.7.
- **Per seed, cap 60.** E0 falls behind persistence between step 28 and step 40, that is, between 4.7 and 6.7 min.
- **E0 by fault type at 5 min (E(30), with persistence in parentheses):**
  - Worse than persistence on five types: LLB 0.692 (0.131), LR 0.914 (0.841), RI 0.461 (0.414), SGATR 0.598 (0.150), SGBTR 0.645 (0.156).
  - Better on the other five: FLB 0.489 (0.812), LOCA 0.375 (1.043), LOCAC 0.390 (1.086), RW 0.352 (0.535), SLBIC 0.507 (0.763).
  - The final twin beats persistence on all ten types (Table II, unchanged).

## Event timing (final_event_timing_summary.csv; 1,005 rollouts)

| | Final twin | E0, matched stopping | E0, original run |
|---|---|---|---|
| Trips caught (of 535) | 96.6% | 96.8% (518) | 95.0% |
| Trips caught within 10 s (share of caught) | 86.1% | 63.9% | 65.2% |
| False trips (in 470 no-trip rollouts) | 35 | 313 | 370 |
| HPI starts caught (of 505) | 99.0% | 98.6% (498) | |
| HPI starts caught within 10 s (share of caught) | 74.2% | 48.4% | |
| False HPI starts (in 500 no-HPI rollouts) | 99 | 406 | 416 |

## Held-out severities, split v2 (198 runs; heldout_bootstrap.csv, heldout_neighbor_comparison.csv)

| Quantity | v2 final twin | v2 E0, matched stopping | v2 E0, original run | Persistence |
|---|---|---|---|---|
| E(1) | 0.333 | 0.325 | | 0.286 |
| E(10) | 0.394 | 0.509 | | 0.673 |
| E(30) | 0.269 [0.185, 0.383] | 0.657 [0.565, 0.771] | 1.126 | 0.889 |
| Skill horizon (cap 30) | 0 | 0 | | |

On the 40 band runs, E0 E(30) is 0.564 with neighboring severities (v1 training) and 0.612 without them (v2 training).

## Paper changes made (Final_Paper.tex, 2026-12-14)

- Abstract, Sec. 1 finding (1), Sec. 3.2 (stopping rule now shared), Sec. 4.2 (text and Table I E0 column), Fig. 1 (E0 curves), Sec. 4.3 (E0 event numbers), Sec. 4.5 (E0 held-out E(30)), Sec. 4.8 (original-stopping result reported as a negative result), Sec. 5, and the Data and Code Availability statement (RTX 5050 retrain).
- The sentence about the unpadded W = 10 one-step twin was removed. That model was also stopped on one-step loss, so it no longer isolates the training objective.

## Open item

Commit `Final Update/E0_matched_run/`, `prepare_e0_matched.py` and `Final_Update_E0matched.ipynb` to the repository, then cite the new commit in the paper. The paper still cites c6c9cfd.
