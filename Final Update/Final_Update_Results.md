# Final Update Results

**For:** the agent helping George write the course paper and the NPIC&HMIT 2027 full paper.
**Written:** 2026-12-06, from the executed `Final_Update.ipynb` (run on virginia 2026-12-05, EXIT 0, 401.6 min) and the K = 30 side check (`k30_side_check.py`, 2026-12-06, EXIT 0). **Updated 2026-12-09** after rerun 2 (virginia, EXIT 0, 28.8 min; reused every saved model and trained only the matched E0). All E0 numbers are from rerun 2; final-twin numbers were unchanged by the rerun.

Every number below comes from a notebook output or a CSV in `outputs/`. The source is given as notebook section and file. Do not use a number that is not here or in the notebook. Interpretation is in the notebook's Analysis cells and Summary.

---

## 1. Conventions

- **Data:** NPPAD (Qi et al. 2022), commit `a8d54ed`; 96 variables at 10 s steps. Split v1 (Update 1): 592 train, 198 validation, 201 test fault runs, 1 steady test run. 10 graded fault types: FLB, LLB, LOCA, LOCAC, LR, RI, RW, SGATR, SGBTR, SLBIC.
- **E(k):** RMS error over all 96 variables, in training σ units (v1 statistics), k steps (k × 10 s) ahead. Averaged over the start points of each run, then over runs. "First 3 min" means the 18 starts in the first 3 minutes after fault onset. Unless stated, E(k) is the mean over seeds.
- **Skill horizon:** number of leading steps where the twin beats persistence, capped at 30 (5 min); the cap 60 (10 min) is a margin check. Losing step 1 gives 0, even if every later step is won.
- **Overtake step:** first k after which the twin beats persistence at every later step to 60 ("never" if none).
- **Uncertainty:** seed spread (min to max over seeds) and 95% bootstrap intervals (2,000 resamples of whole test runs, seed-averaged curve per run).
- **Models:**
  - **Final twin (W5_K20):** one LSTM layer, 128 units, residual output (next = last + change), input window W = 5, trained on its own K = 20-step rollouts. Adam 1e-3, batch 512. Stopped on the validation rollout score (mean E(1..30), first-3-minute starts), patience 20, cap 300. 5 seeds: 42, 1, 2, 3, 4.
  - **One-step twin (E0), matched:** same network, W = 5 and padding as the final twin, trained on one-step loss (stopped on one-step validation loss, patience 10, cap 150). 5 seeds. The only difference from the final twin is one-step vs. K-step rollout training (George, 2026-12-09).
  - **Proposal E0 (side row only, Section 9.1):** W = 10, unpadded, the proposal baseline. Kept for continuity with earlier milestones.
  - **Baselines:** persistence (repeat the last row) and linear extrapolation.
- **Padding:** each run gets 29 copies of row 0 prepended, so every W has the same training targets and start points. A check in the notebook shows padding does not change the persistence or linear errors (21,546 start/step pairs, Section 3).

---

## 2. Selecting W and K (validation only, 3 seeds each, K = 10 for the W sweep)

**Rule, set before the run:** the lowest mean validation rollout score wins. A value whose mean falls inside the winner's seed range counts as a tie, and the smallest tied value wins.

### Window W (Section 5 to 6; `exp1_validation_summary.csv`, `exp1_test_summary.csv`)

| W | Val score mean (min to max) | Val E(30) | Test E(30) | Training min (mean) |
|---|---|---|---|---|
| 1 | 0.124 (0.118 to 0.132) | 0.179 | 0.184 | 7.9 |
| **5** | **0.107 (0.105 to 0.109)** | 0.155 | 0.160 | 9.8 |
| 10 | 0.126 (0.126 to 0.127) | 0.179 | 0.188 | 5.4 |
| 15 | 0.109 (0.106 to 0.114) | 0.153 | 0.158 | 8.6 |
| 20 | 0.112 (0.111 to 0.114) | 0.159 | 0.163 | 9.4 |
| 30 | 0.116 (0.110 to 0.122) | 0.172 | 0.176 | 11.5 |

- W = 5 won outright (no tie). Every W has skill 30 (and 60) on every seed.
- W = 10 is worse than both neighbors on validation and test; no explanation found, reported as is.
- Padded W = 10 vs Update 2's unpadded K10 long, same 3 seeds: val E(30) 0.168 to 0.193 vs 0.154 to 0.176.

### Rollout length K (Section 7, 7.1; `exp2_validation_summary.csv`, `exp2_test_summary.csv`, `k30_side_check_*.csv`)

| K | Val score mean (min to max) | Val E(1) | Val E(30) | Test E(1) | Test E(30) | Training min (mean) |
|---|---|---|---|---|---|---|
| 5 | 0.154 (0.143 to 0.164) | 0.090 | 0.246 | 0.097 | 0.236 | 4.1 |
| 10 | 0.107 (0.105 to 0.109) | 0.096 | 0.155 | 0.102 | 0.160 | 9.8 |
| **20** | **0.088 (0.084 to 0.091)** | 0.111 | 0.111 | 0.120 | 0.114 | 22.6 |
| 30 (side check) | 0.090 (0.088 to 0.093) | 0.123 | 0.101 | 0.134 | 0.105 | 33.9 |

- K = 20 won outright. K = 30 was run afterward as a side check, not part of the selection. Its mean falls inside K = 20's seed range, so the rule would still choose K = 20.
- **Early-accuracy trade-off:** larger K lowers late error and raises early error. Test E(k) by time ahead (first-3-min starts, 3 seeds; `k30_side_check_curves_test.csv`):

| Time ahead | K = 10 | K = 20 | K = 30 | Persistence |
|---|---|---|---|---|
| 10 s | 0.102 | 0.120 | 0.134 | 0.145 |
| 30 s | 0.085 | 0.094 | 0.107 | 0.234 |
| 1 min | 0.087 | 0.088 | 0.097 | 0.327 |
| 2 min | 0.096 | 0.082 | 0.087 | 0.443 |
| 3 min | 0.109 | 0.081 | 0.084 | 0.506 |
| 5 min | 0.160 | 0.114 | 0.105 | 0.590 |

  Validation shows the same pattern (`k30_side_check_curves_validation.csv`). For plant fault simulation, early accuracy matters most (George): by 5 min the plant has tripped or settled, which is why the horizon is capped at 5 min. K = 20 is near-best from 1 to 3 min and beats persistence at every step.

---

## 3. Final twin on the test set (201 test runs × 5 seeds; Section 9)

### Headline (Sections 9.1, 9.3; `final_test_seed_spread.csv`, `final_test_bootstrap.csv`)

| Quantity | Final twin | One-step twin (E0) | Persistence |
|---|---|---|---|
| Skill horizon (cap 30), bootstrap | **30 [30, 30]** | 6 [5, 6] | |
| Skill horizon per seed | 30 on all 5 (60 of 60 at cap 60) | 5 to 8 | |
| E(1), bootstrap | 0.121 [0.089, 0.161] | 0.074 [0.062, 0.088] | 0.145 |
| E(10), bootstrap | 0.088 [0.075, 0.106] | 0.670 [0.618, 0.722] | 0.415 |
| E(30), bootstrap | **0.115 [0.100, 0.132]** | 4.088 [3.872, 4.310] | 0.590 |
| E(30), seed range | 0.109 to 0.118 | 1.66 to 9.02 | |
| E(50), every start, seed range | 0.175 to 0.183 | 3.6 to 23.5 | |
| Steady run E(50), seed range | 0.058 to 0.097 | 3.0 to 21.2 | 0.033 |
| 41 always-moving variables: E(30), seed range | 0.092 to 0.111 | 1.21 to 2.23 | 0.582 |

- **Against Update 2** (K10 long, W = 10, 5 seeds; `Update 2/outputs/test_bootstrap.csv`): test E(30) 0.169 [0.144, 0.197] → **0.115**, about **32% lower**. E(1) about the same (0.116 vs 0.121). (Chat on 2026-12-06 said "about 40%"; that compared with the padded W10 K10 run, 0.188. Use 32%.)
- At 10 s the twin's interval overlaps persistence; by 100 s it is clearly ahead.
- **Proposal E0 side row** (W = 10, unpadded; `final_test_seed_spread.csv`): skill 4 to 8 (mean 6.4), E(1) 0.083, E(10) 0.509, E(30) 2.524 (seed range 1.32 to 3.54). The matched E0 is a little better at step 1 and no better at 5 min (seed ranges overlap). Matching W and padding does not close the gap, so the gap comes from rollout training.
- Matched E0 training (Section 9): 66 to 86 epochs, about 2 min each; validation rollout score at the stopping epoch 0.83 to 2.82 (final twin 0.084 to 0.091).

### Per fault type (Sections 9.2 to 9.4; `final_test_skill_by_type_and_seed.csv`, `final_test_bootstrap.csv`, `final_test_overtake_*.csv`)

| Type | Runs | Skill (cap 30), all 5 seeds | E(30) [95% CI] | Persistence E(30) | Overtake step |
|---|---|---|---|---|---|
| FLB | 20 | 30 | 0.100 [0.079, 0.125] | 0.812 | 1 |
| LLB | 21 | 0 | 0.066 [0.046, 0.096] | 0.131 | 2 (7.4% of resamples never) |
| LOCA | 20 | 30 | 0.138 [0.086, 0.209] | 1.043 | 1 |
| LOCAC | 20 | 30 | 0.139 [0.096, 0.193] | 1.086 | 1 |
| LR | 20 | 30 | 0.198 [0.103, 0.316] | 0.841 | 1 |
| RI | 17 | 0 | 0.149 [0.129, 0.169] | 0.414 | 2 |
| RW | 20 | 30 | 0.182 [0.152, 0.229] | 0.535 | 1 |
| SGATR | 20 | 0 | 0.057 [0.043, 0.081] | 0.150 | 2 (3 on two seeds) |
| SGBTR | 22 | 0 | 0.057 [0.044, 0.079] | 0.156 | 2 (3 on two seeds) |
| SLBIC | 21 | 30 | 0.079 [0.064, 0.092] | 0.763 | 1 |

- The 4 types with skill 0 are slow faults where persistence is nearly exact for the first 10 to 20 s. The twin overtakes by step 2 or 3 and stays ahead to 10 min. E0 never overtakes for any type.
- Bootstrap skill intervals are 0 to 30 for LR, RI, RW and SLBIC (some resamples lose step 1).

### Rollout vs. teacher-forced, RQ1 (Section 9.5; `final_curve_test_first3_methods.csv`, figure F1)

| k (time) | 1 (10 s) | 5 (50 s) | 10 (100 s) | 18 (3 min) | 30 (5 min) | 60 (10 min) |
|---|---|---|---|---|---|---|
| Final twin, rollout | 0.121 | 0.091 | 0.088 | 0.082 | 0.115 | 0.196 |
| Final twin, teacher-forced | 0.121 | 0.062 | 0.050 | 0.033 | 0.046 | 0.074 |
| Final twin, rollout ÷ teacher-forced | 1.0 | 1.5 | 1.8 | 2.5 | **2.5** | 2.6 |
| E0, rollout | 0.074 | 0.258 | 0.670 | 1.587 | 4.088 | 13.586 |
| E0, teacher-forced | 0.074 | 0.052 | 0.044 | 0.031 | 0.045 | 0.071 |
| E0, rollout ÷ teacher-forced | 1.0 | 5.0 | 15.4 | 52.0 | **91.3** | 190.8 |
| Persistence | 0.145 | 0.301 | 0.415 | 0.506 | 0.590 | 0.706 |
| Linear extrapolation | 0.244 | 0.971 | 1.860 | 3.285 | 5.419 | 10.724 |

- Teacher-forced error is nearly identical for the two twins. The gain is entirely in how errors compound.
- Steps (of 60) where the twin beats persistence: final 60, E0 6. Beats linear: final 60, E0 42.

### Event timing (Section 9.6; `final_event_timing_summary.csv`; 201 runs × 5 seeds = 1,005 rollouts from onset)

Events: trip = PWR below 20%; HPI start = WHPI above 10 t/hr, about 10% of full flow (**confirmed by George 2026-12-09**). In the truth, HPI flow is exactly 0 before the fault and jumps to about 90 to 140 t/hr in one step (all 1,011 graded runs; no run peaks between 0.5 and 20 t/hr), so any threshold from 0.5 to 50 t/hr gives the same true events at the same step. The threshold only affects how the twin's smooth predictions are scored. Timing error = twin step minus true step (negative = early).

| Event | Model | True events | Caught | Within 10 s (of caught) | Median error | False events (no-event rollouts) |
|---|---|---|---|---|---|---|
| Reactor trip | Final | 535 | 517 (96.6%) | 445 (86.1%) | 0 | 35 of 470 |
| Reactor trip | E0 | 535 | 508 (95.0%) | 331 (65.2%) | 0 | 370 of 470 |
| HPI start | Final | 505 | 500 (99.0%) | 371 (74.2%) | -1 step | 99 of 500 |
| HPI start | E0 | 505 | 469 (92.9%) | 304 (64.8%) | 0 | 416 of 500 |

- By type (final twin): trip timing within 10 s for 89 to 97% of caught trips in FLB, LOCA, LOCAC, RW.
- Weak spots: RW HPI timing (28% within 10 s, median 20 s early). SGBTR: only 3 of 10 trips and 5 of 10 HPI starts caught; caught trips median 80 s early. False HPI starts mostly in LR (27 of 100), RI (18 of 45), LLB (16 of 105).
- Update 2 (for comparison, from the brief): trips 96% caught, 80% within 10 s, 6% false.

### Error analysis (Sections 9.7 to 9.9; `final_per_variable_*.csv`, `final_loop_ratio_consistency.csv`, figure F7)

- **LOCA:** STRB (reactor building release rate) and WLR (RCS leak flow) carry 27% and 22% of the twin's squared error at k = 10 (Update 2: 25% and 22%).
- **RW:** HTR (pressurizer heater power) carries 20% at k = 10. The twin is worse than persistence on power variables at k = 10 (PWR 0.176 vs 0.059 σ) and about 2x better by k = 30 (about 0.27 vs 0.50).
- **SGATR, LLB:** HTR leads (36%, 16% at k = 10). Several next-largest variables are flat in the truth (persistence error 0), so this is drift of about 0.08 to 0.19 σ. HTR is in the top error for every type (on/off heater switching).
- **Loop symmetry** (symmetric faults, loop B = 1x or 2x loop A in PCTRAN): truth gap ≤ 0.0001 σ (WRCA/WRCB 0.004 to 0.005). Twin median gap 0.011 to 0.023 σ at k = 10, 0.019 to 0.032 at k = 30 (Update 2: 0.015 to 0.020 and 0.029 to 0.057). At k = 30 the gap is still 35 to 100% of the loop B error.
- **Example trajectories (F7):** LOCA tracked closely. The predicted pressurizer level goes slightly negative (about -5%) after emptying; truth stays at 0. SGATR: the twin predicts a power dip of about 2% that does not happen and overshoots the pressure drop by about 1 bar (values read from the figure).

---

## 4. Held-out severities (Section 10; split v2)

**Design:** the top 20% of |severity| in each graded type is held out (198 runs: 20 per type, 16 RI, 22 SGBTR). The rest go to 594 training and 199 validation runs. New normalization from v2 training runs; scores are converted to v1 σ units exactly. Final config and matched E0 (W = 5, padded) retrained on v2, 5 seeds each. The held-out runs were scored once. 7 variables never move in v2 training (QRHR, QFCL, EBK, MDBR, MCRT, MGAS, TCRT).

### All held-out runs (Section 10.2; `heldout_bootstrap.csv`, `heldout_by_seed.csv`)

| Quantity | v2 final twin | v2 E0 | Persistence |
|---|---|---|---|
| Skill (cap 30), pooled | **0** (all seeds) | 0 | |
| E(1) [95% CI] | 0.333 [0.222, 0.448] | 0.323 | 0.286 |
| E(10) [95% CI] | 0.394 [0.239, 0.579] | 0.551 | 0.673 |
| E(30) [95% CI] | **0.269 [0.185, 0.383]** | 1.126 | 0.889 |
| E(50), every start, seed range | 0.293 to 0.320 | 1.85 to 2.45 | |

- Pooled skill is 0 because the twin loses step 1, mainly on LR (E(1) 2.22 vs persistence 1.44). SGATR and SGBTR are also slightly worse at step 1 (0.036, 0.039 vs 0.026).
- Per type, skill 30 on all seeds for FLB, LOCA, LOCAC, RI, RW, SLBIC; LLB 4 of 5 seeds; SGATR 1 of 5; LR and SGBTR 0. The twin overtakes at step 1 or 2 everywhere except **LR (step 17, about 3 min)**.
- LOCAC E(30) 0.590 [0.116, 1.515]: a few runs far off.

### Same runs, with vs. without training neighbors (Section 10.3; `heldout_neighbor_comparison.csv`, figure F5)

40 split-v1 test runs fall in the held-out band (4 per type).

| Comparison (final config) | Skill [CI] | E(1) | E(10) [CI] | E(30) [CI] |
|---|---|---|---|---|
| (b) v1 twin, trained with neighbors | 30 [30, 30] | 0.258 | **0.120** [0.086, 0.160] | **0.170** [0.119, 0.236] |
| (a') v2 twin, never saw the band | 0 [0, 30] | 0.364 | **0.324** [0.103, 0.605] | **0.220** [0.138, 0.330] |
| Persistence | | 0.321 | 0.635 | 0.880 |

- Without neighbors: about 30% worse at 5 min and 2.7x worse at 100 s; the gap is largest in the first 3 minutes. Still far ahead of persistence after step 1. Key limitation: the twin interpolates between trained severities much better than it extrapolates, especially early.
- E0 adds nothing here: it diverges either way (E(30) 3.75 with neighbors, 1.08 without, vs persistence 0.880).

---

## 5. RQ2: operator-variable tolerance horizon (Section 11; test, 201 runs × 5 seeds, first-3-min starts)

**Question:** how long does the twin stay within a fixed physical tolerance on the variables an operator acts on? H_tol = number of leading steps where the mean absolute error (MAE) stays within the tolerance (cap 30).

**Tolerances** (D17; sources in `Final_Update_Plan.md` Experiment 4 and `Literature/Annotated_Bibliography.md`). Operational band from 3-loop Westinghouse FSAR Ch. 15 allowances and tech specs (V.C. Summer, Beaver Valley 2, NUREG-1431, SONGS-1 simulator certification). Strict band from a 1991 ANS-3.5 draft criterion, using **assumed instrument spans** (power 0 to 120%, RCS 1000 psi, Tavg 100°F, SG pressure 1200 psig, levels 0 to 100%; George to confirm). The strict band is secondary until ANSI/ANS-3.5-2009 is checked (George to get it via the ISU library).

### H_tol (Section 11; `rq2_h_tol.csv`, figure F8)

| Variable | Operational tolerance | Twin H_tol [seed min, max] (cap 30) | Persistence | Twin MAE at 5 min | Persistence MAE at 5 min | Strict tolerance | Twin strict H_tol |
|---|---|---|---|---|---|---|---|
| PWR (reactor power) | ±2 % | **3** [1, 9] (boot 1 to 17) | 1 | 2.75 % | 18.35 % | ±1.2 % | 0 |
| P (RCS pressure) | ±4.5 bar | 30 [30, 30] | 3 | 2.45 bar | 14.99 bar | ±0.69 bar | 0 |
| LVPZ (pressurizer level) | ±5 % | 30 [30, 30] | 5 | 2.47 % | 14.94 % | ±1.0 % | 1 |
| TAVG (average coolant temp.) | ±2.2 °C | 30 [30, 30] (54 of 60) | 3 | 1.31 °C | 7.51 °C | ±0.56 °C | 3 |
| SCMA (subcooling margin) | ±3 °C | 30 [30, 30] | 6 | 1.35 °C | 8.89 °C | ±0.66 °C | 2 |
| NSGA (SG A level) | ±5 % | 30 [30, 30] | 11 | 1.00 % | 6.80 % | ±2.0 % | 30 |
| NSGB (SG B level) | ±5 % | 30 [30, 30] | 12 | 0.82 % | 6.84 % | ±2.0 % | 30 |
| PSGA (SG A pressure) | ±2 bar | 30 [30, 30] | 19 | 0.85 bar | 2.81 bar | ±0.83 bar | 28 [22, 30] |

- The twin's MAE is below persistence at every step to 5 min for all 8 variables, PWR included.
- PWR fails because power drops from 100% to near 0 within seconds at a trip, so a 10 s timing miss is a large power error. PWR H_tol per type: 0 for FLB, LOCA, LOCAC; 1 to 3 for LR, RI, RW, SLBIC; 17 LLB, 25 SGATR, 23 SGBTR (`rq2_h_tol_by_type.csv`).
- **LOCAC is the weak type** (operational H_tol: P 9, TAVG 8, SCMA 15); all other types are 30 except PWR.

### Share of individual rollouts within tolerance (Section 11.1; `rq2_share_within_tolerance.csv`)

| Method, band | Minutes ahead | PWR | P | LVPZ | TAVG | SCMA | NSGA | NSGB | PSGA |
|---|---|---|---|---|---|---|---|---|---|
| Twin, operational | 1 | 75% | 95% | 95% | 95% | 96% | 99% | 99% | 95% |
| Twin, operational | 3 | 72% | 91% | 93% | 90% | 94% | 99% | 99% | 95% |
| Twin, operational | 5 | 66% | 89% | 90% | 87% | 92% | 98% | 99% | 91% |
| Persistence, operational | 5 | 66% | 38% | 42% | 45% | 45% | 59% | 58% | 54% |
| Twin, strict | 5 | 44% | 27% | 35% | 34% | 46% | 88% | 91% | 69% |
| Persistence, strict | 5 | 56% | 22% | 24% | 40% | 30% | 48% | 47% | 44% |

- Persistence is within ±2% power more often than the twin at 1 min (83% vs 75%): it is exact when power does not change and far off when it does.
- Even for variables that pass on the mean, up to 13% of rollouts leave the operational band by 5 min.

---

## 6. Normal operation (Section 12; `normal_summary.csv`, `normal_h_eps_final.csv`, figure F6)

4 normal power ramps, 30 min (180 steps). H_0.2 = number of leading steps with E(k) at or below 0.2.

| Model | Seeds | H_0.2 mean (min to max) |
|---|---|---|
| Proposal baseline | 1 | 8 |
| Proposal rollout-trained K = 10 | 1 | 61 |
| Proposal control (faults only) / fine-tuned with 3 ramps | 1 | 92 / 91 |
| Update 2 K10 long | 5 | 66.8 (59 to 75) |
| **Final twin (W5_K20)** | 5 | **111.8 (93 to 130)** |
| Persistence | | 180 (never exceeds 0.2) |
| Linear extrapolation | | 23 |

- Better than Update 2, still behind persistence at every step. Supports D14/D17: recommend persistence (or a normal-operation model) until a fault is detected, then the fault twin. Recommended, **not implemented**.

---

## 7. Negative and mixed results to report (handbook: do not hide them)

From the Final Update (earlier ones are listed in `Paper_Agent_Brief.md` Section 3):
- Held-out severities: pooled skill 0. LR loses to persistence for about 3 min, and without neighbors the error is 2.7x higher at 100 s.
- Larger K costs first-step accuracy. At 10 s the final twin (0.121) is behind E0 (0.074) and only slightly ahead of persistence (0.145). K = 30 gave no gain.
- The W sweep is uneven (W = 10 worse than its neighbors); W matters much less than K.
- RQ2: reactor power is within ±2% for only 30 s; LOCAC is weak on P, TAVG and SCMA; the strict band mostly fails.
- Normal operation: still behind persistence.
- Physical inconsistencies: slightly negative pressurizer level (F7), drift on flat variables, loop pairing only approximate.
- SGBTR trip and HPI events mostly missed (3 of 10, 5 of 10).

---

## 8. Figures (`figures/`, PNG 300 dpi and PDF)

| Figure | File | Caption (draft) |
|---|---|---|
| F1 | `F1_rollout_vs_teacher_forced` | Test error E(k) vs. minutes ahead (log scale; 201 runs, first-3-min starts, 5 seeds; band = seed range). Rollout vs. teacher-forced for the final and one-step twins, with persistence and linear extrapolation. Dotted line: 5-min horizon. |
| F2 | `F2_type_heatmap` | Final twin error ÷ persistence error per fault type and minute ahead (seed mean; blue = twin better). Red only at the first step for SGATR, SGBTR, LLB. |
| F3 | `F3_window_sweep` | Validation E(30) (mean, seed range; 3 seeds) and mean training time vs. input window W, at K = 10. |
| F4 | `F4_rollout_length` | Validation E(30) and E(1) (mean, seed range; 3 seeds) and mean training time vs. rollout training length K, at W = 5. K = 30 (open markers, dotted) is a side check outside the selection. |
| F5 | `F5_heldout_severity` | Left: held-out severities (198 runs, 5 seeds), final and one-step twins vs. persistence. Right: the 40 band runs, twin trained with neighbors (v1) vs. without (v2). |
| F6 | `F6_normal_ramps` | Normal power ramps (4 ramps, 30 min): final twin (5 seeds, band = seed range) vs. persistence; dotted line ε = 0.2. |
| F7 | `F7_example_trajectories` | Middle-severity LOCA and SGATR test runs: truth, persistence and final twin (seed mean, band = seed range) for selected variables in physical units. |
| F8 | `F8_rq2_tolerance` | RQ2: MAE ÷ operational tolerance for 8 operator variables (test, 5 seeds); below 1 = within tolerance. |

---

## 9. Still to confirm with George before the paper states them

1. ~~HPI start threshold~~: **settled 2026-12-09**, keep WHPI above 10 t/hr (Section 3, Event timing).
2. ~~Strict band~~: **settled 2026-12-09 (George): keep it as a secondary yardstick.** State the assumed instrument spans. Only SG pressure (PSGA, MAE 0.85 bar vs 0.83 bar tolerance at 5 min) is close enough for the span to change its verdict; the others fail by 2 to 6x or pass clearly. Say plainly that ANS-3.5's 1% / 2% criteria are steady-state, and that applying them to transients is stricter than the standard (its transient criteria are qualitative). ANS-3.5 is the accuracy bar for operator-training simulators (10 CFR 55.46 via RG 1.149 Rev. 4); the twin is not one, and the band is only a yardstick. Cite ANSI/ANS-3.5-2009 if George obtains it; otherwise cite the draft plus RG 1.149 and say so. Suggested sentence: "Even under a simulator-certification accuracy band (ANS-3.5's steady-state criterion, applied here to transients), the SG levels stay within tolerance for 5 minutes; the other variables do not, so the twin supports operator look-ahead but is not a substitute for a certified simulator."
3. ~~Selection rule wording~~: **settled 2026-12-09 (George).** Use: "W and K were chosen by lowest mean validation rollout score over 3 seeds; a value whose mean fell within the winner's seed range would count as a tie, broken toward the smaller value. The rule was fixed before training, and no ties occurred." (It generalizes the plan's tie-break; the plan's version, this one, and plain lowest-score all give W = 5, K = 20.)
4. ~~E0 baseline~~: **settled 2026-12-09 (George): retrained as a matched baseline** (W = 5, padded, one-step training), so the final-vs-E0 comparison changes only the training. Rerun 2 done the same day; numbers above. The proposal E0 is a side row in Section 3.
