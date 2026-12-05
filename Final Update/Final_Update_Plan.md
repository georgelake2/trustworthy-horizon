# Final Update: Implementation Plan

**For:** the agent that builds and runs `Final Update/Final_Update.ipynb`, the last programming step of the project. After this notebook, only paper writing remains (brief: `Final Update/Paper_Agent_Brief.md`).

**Written:** 2026-12-03, from George's decisions after the Update 2 presentation. **Updated 2026-12-05:** RQ2 added (Experiment 4); switched system not built.

---

## 0. Read first (in this order)

1. `Project_Guide.md`, Section 0: rules for agents.
   - Research integrity: never fabricate.
   - Notebook style.
   - Comments go above the code, never trailing.
   - No em dashes.
   - Data is read-only.
2. `Project_Guide.md`, Sections 1 and 12: status and decisions.
3. `Update 2/Update2_Evidence.ipynb` (with saved outputs). This is the code base to copy from. Its Sections 1 to 4 (setup, split and data, evaluation tools, training tools) are the pipeline this notebook reuses. Its Section 14 is the Update 2 summary.
4. This plan.

Do not re-open decisions listed in Section 2 below. Ask George before changing scope.

---

## 1. Where the project stands

**Main result (Update 2):** one LSTM twin of all 96 NPPAD plant variables, trained on 10-step rollouts of its own predictions ("K10 long"), beats persistence through the first 5 minutes of a fault on all 5 seeds.

| Quantity | Value |
|---|---|
| E(30) at 5 min | 0.169 [0.144, 0.197] |
| Persistence E(30) | 0.590 |
| Skill horizon | 30/30 [30, 30] |
| One-step twin (E0) skill horizon | 6 [5, 7] |
| Rollout / teacher-forced error at 5 min | 3.9× (E0: 56×) |
| Trips predicted | 96% |
| False trips | 6% (E0: 59%) |

The work since the proposal confirmed the result rather than improving it. Changing the stopping rule gave about 9% lower E(30), within seed noise.

**Open threats:**
- **Interleaved split:** test faults have training neighbors at nearby severities.
- **Input window:** W has never been varied.
- **Rollout length:** K has never gone above 10.

---

## 2. Decisions already made (do not re-litigate)

| Topic | Decision | Source |
|---|---|---|
| Network | 1-layer LSTM, 128 units, residual output (next = last + change), Adam 1e-3, batch 512 | Update 2 Section 2 |
| Stopping rule | Stop on validation rollout score (mean E(k), k = 1..30, starts in the first 3 min, val runs), patience 20, cap 300 epochs | Update 2 Section 4 (`train_twin`) |
| Fault horizon | Headline 5 min (cap 30 steps), curves to 10 min (60 steps) as a margin check. **No 30-min fault rollouts.** 5 min is already long in a fault. | George 2026-12-03 |
| Evaluation starts | Rows 11 to 28 (first 3 min after onset at row 11 = 110 s); every-start numbers are secondary | D6 |
| Metric | E(k) = RMS over the 96 variables in training-σ units, averaged over starts per run, then over runs (seed-averaged per run for pooled curves) | Update 2 Section 3 |
| Baselines | Persistence (the one to beat), linear extrapolation; teacher-forced as a diagnostic floor | Update 2 Section 11 |
| Normal operation | **Not an experiment any more.** The recommended configuration is persistence in normal operation, with the fault twin taking over once a fault is detected (switched system). Probably not implemented; the paper recommends it. Do not spend time on ramp training or more normal-operation seeds. | George 2026-12-03, Guide 1.5 |
| RQ2 (operator-variable tolerance horizon) | **Back in scope: must be covered** (reverses 2026-12-02). See Experiment 4 below. | George 2026-12-05 (Guide D17) |
| Switched normal/fault system | Not built. The paper recommends it as a side note. | George 2026-12-05 |
| Variables | All 96, never downselected | Guide 0.2 |

---

## 3. Experiments, in George's priority order

Every choice is made on the **validation** runs of the interleaved split. The held-out severity test (Experiment 3) is run **once**, after W and K are chosen.

### Experiment 1: Input window sweep (priority 1, most likely to improve the model)

- **Values:** W = 1, 5, 10, 15, 20, 30. George added 15 and 20 after the presentation.
- **Everything else fixed:** K = 10, Update 2 stopping rule, same split and normalization (`Update 1/outputs/provisional_split_v1.csv`, `norm_stats_v1.csv`).
- **Seeds:** 3 per W (42, 1, 2). The winner later goes to 5 (Section 4).
- **Padding, needed so all W are comparable:**
  - The fault starts at row 11 (110 s), with only 11 steady rows before it. A start at row 11 needs rows 11 − W + 1 to 11, so W > 12 does not fit.
  - **Rule:** prepend W_max − 1 = 29 copies of each run's first row (the steady full-power state) to every run, for **every W**, in training and evaluation alike. Then every W sees the same training targets and the same evaluation starts.
  - Justification for the paper: a real plant logs continuously, so before the fault the history is steady operation.
  - Shift all row indices accordingly. Onset and the first-3-min starts move by +29. Keep a single constant for this.
  - Check that persistence and linear extrapolation are unchanged by the padding at the evaluation starts.
- **W must become a parameter.** In Update 2 it is a global used inside `rollout`, `one_step`, `baseline_table`, `make_windows`, `cut` and the validation rollout set.
- **Report:**
  - Validation and test E(k) curves per W.
  - E(1), E(10), E(30) and skill (cap 30) per W, with seed spread.
  - Training time per W.
  - A figure of E(30) vs W with the seed min-max.
  - Note whether W = 10 here reproduces Update 2's K10 long within seed noise; it should be close, though the padding adds a few steady-state training windows.
- **Hypothesis to discuss in the Analysis:** more history may help with latched trips and pressurizer heaters and sprays (hysteresis). For early starts, most of a long window is steady state.

### Experiment 2: Rollout training length K = 20 (follows from the presentation)

- **Never tried before.** Proposal results (seed 42, validation, stopping on one-step loss): K = 2, 5, 10 gave E(30) 0.78 / 0.24 / 0.19, trained in 128 / 319 / 804 s.
- **Run:** K = 5, 10, 20 under the Update 2 stopping rule, 3 seeds each.
  - Use the W chosen in Experiment 1, or W = 10 if Experiment 1 is still running. State which.
  - K = 10 at W = 10 can reuse Experiment 1's W = 10 models.
- **Watch:**
  - GPU memory: K = 20 doubles the unrolled graph. Lower the batch size only if needed, and record it.
  - Training windows: a run must have W + K rows per window, so slightly fewer windows at K = 20. Report the counts.
- **Report:** the same table and curves as Experiment 1, plus training time. Does the gain from K level off?

### Choose the final configuration

- **Rule:** pick W and K by the validation rollout score and validation E(30), with seed spread.
- **Tie-break:** if the best is within seed noise of W = 10, K = 10, keep the simpler or cheaper one and say so.
- **Record** the choice and its reason in Guide Section 12 (D4 for W; add a row for K).
- **Then:**
  - Train the chosen configuration to 5 seeds (42, 1, 2, 3, 4).
  - Rerun the Update 2 test evaluation on it:
    - pooled and per-type E(k)
    - bootstrap intervals (2,000 resamples of whole test runs)
    - overtake step
    - rollout vs teacher-forced
    - scram timing
    - per-variable error
    - loop consistency
    - **also** E(k) on the 41 always-moving variables (D2 says report both)
  - Copy and adapt the Update 2 Sections 9 to 13 code; do not re-derive it.

### Experiment 3: Held-out severity split (priority 2, verification)

**Goal:** check that the result holds on fault severities the twin has never seen. This is the final, untouched test.

**Split v2:**
- Within each of the 10 graded types, rank the usable runs (exclusions as in `provisional_split_v1.csv`) by |severity|. RI severities are negative, so use the magnitude.
- The top 20% become the **held-out test** set.
- The remaining 80% are dealt into train and validation in the same interleaved way as v1, keeping the 60:20 ratio, i.e. 75/25 of the remainder.
- Save the split as `Final Update/outputs/split_v2_heldout.csv`, with a `reason` column like v1.
- Print counts per type.

**Normalization:**
- Compute new mean and σ from the v2 training runs only, using the same σ floor rule as v1 (σ = 1 where σ = 0). Save as `norm_stats_v2.csv`.
- Train in v2 z-units.
- **For reporting, score in v1 σ units:** convert predictions back to raw, then to v1 z. That puts every E(k) in the paper on one scale. State this in the notebook.

**Models:**
- The final configuration, 5 seeds.
- The E0 one-step baseline, 5 seeds (cheap, about 2 min each), for contrast.

**Evaluation, run once:**
- On the held-out runs: E(k), skill vs persistence, overtake step, bootstrap intervals, per type.
- **Key comparison, same severity band, with vs. without neighbors:**
  - (a) the v2 model on its held-out runs, vs.
  - (b) the interleaved-split final model on the v1 *test* runs that fall in the same top-20% |severity| band.
  - Do **not** score the interleaved model on its own training runs.

**Report honestly either way.** If the twin no longer beats persistence on unseen severities, that is the result.

### Experiment 4: RQ2, operator-variable tolerance horizon (added 2026-12-05, George: must be covered)

**Question:** in the first minutes of a fault, how long does the twin stay within a fixed tolerance on the variables an operator acts on (e.g., core power, pressurizer pressure and level, SG level)? RQ1 = beats persistence (relative); RQ2 = accurate enough to trust (absolute).

- **Variables and tolerances: decided 2026-12-05 (George)**, sourced from 3-loop Westinghouse FSAR Chapter 15 initial-condition allowances (the "operational band"). Sources in `Literature/Annotated_Bibliography.md`, section "Operator-variable tolerances (RQ2)".

  | Variable | Tolerance | Source |
  |---|---|---|
  | PWR, core thermal power (%) | ±2 % | [VCSummer2022FSAR15] 15.1.2.2 calorimetric error; [NRC2021NUREG1431v1] SR 3.3.1.2 (+2% RTP) |
  | P, RCS pressure (bar) | ±4.5 bar | [VCSummer2022FSAR15] +54/-65 psi (larger side, 65 psi = 4.48 bar) |
  | LVPZ, pressurizer level (%) | ±5 % | [BVPS2_2022FSAR15] 15.2.8.2 nominal + 7% error |
  | TAVG (°C) | ±2.2 °C | [BVPS2_2022FSAR15] 15.0.3.2, 4°F |
  | SCMA, subcooling margin (°C) | ±3 °C | Derived: root-sum-square of the P tolerance through the Tsat slope (about 0.52 °C/bar, so 2.3 °C) and the Tavg tolerance (2.2 °C) = 3.2 °C |
  | NSGA and NSGB, SG narrow-range level (%) | ±5 % | [BVPS2_2022FSAR15] +7 / -10.3%; [SCE1992SONGS1] allowed 2% (strict) |
  | PSGA, SG A pressure (bar) | ±2 bar | [SCE1992SONGS1] allowed deviation 30 psig (2.1 bar) |
  | HPI start (WHPI > 0) and reactor trip timing | ±10 s | One NPPAD sample; no regulatory number (state this) |

  - **Strict band (secondary test):** ANSI/ANS-3.5 simulator fidelity, 1% of instrument loop range (power, Tavg, RCS and SG pressure, pressurizer level) or 2% (SG level) [ANS1991draft; NRC2011RG1149]. Needs assumed spans (state them). The ANS numbers come from a draft copy and quoting documents; get the published 2009 edition through the ISU library before citing.
  - ANS-3.5 and the FSAR allowances are steady-state criteria; applying them during transients is our adaptation, and the paper must say so.
- Uses the final configuration's saved models on the v1 test runs (inference only, CPU is fine, like `Update 2/figures_src/type_curves.py`). Same starts (first 3 min after onset).
- **Report:**
  - Error in physical units per chosen variable vs k.
  - Per-variable H_eps (steps within tolerance), per type, with seed spread and bootstrap intervals over test runs.
  - Per-variable skill vs persistence as a floor.
  - Event timing on those variables (e.g., trip, safety injection) where it applies.
- Deliverable: one table and one figure (F8) for the paper.

### Item 5: Normal operation (George: probably not implemented)

- **No new experiments.** For the paper, the notebook only needs to collect the existing normal-operation evidence into one table and one figure:
  - Update 2 Section 12.
  - `Update 2/outputs/normal_h_eps_k10_long.csv`.
  - Proposal `Normal_Operation.ipynb` outputs.
- Also add the chosen final configuration's H_0.2 on the 4 ramps, using the same code as Update 2 Section 12.
- **Switched-system prototype: not built (George, 2026-12-05).** The paper recommends it. Design notes are in Guide 1.5.

### Optional (ask George before doing)

- Per-variable error for all 10 fault types instead of 4. Cheap: saved models, CPU.
- Teacher-forced error plotted against time since onset per type, to explain the dip-then-rise in the teacher-forced curve. Inference only so far.
- Log scaling combined with K = 10 (Guide 1.5).

---

## 4. Notebook layout: `Final Update/Final_Update.ipynb`

Same style as Update 2. Every code cell has a Markdown cell before it (what and why, written for a classmate who knows Python and basic NNs but not PWRs or NPPAD) and an **Analysis** Markdown cell after it, written from the saved outputs, never from scratch runs. Comments go above the code.

1. Purpose: what this notebook adds, links to Update 2.
2. Setup:
   - Paths relative to `Final Update/`.
   - `RETRAIN = False`, so saved models are reused.
   - A `SMOKE` flag (2 epochs, 1 seed, few runs) for quick tests.
3. Data, split v1, normalization, padding.
4. Evaluation tools, parameterized by W.
5. Training tools, parameterized by W and K. Use the model name scheme `W{W}_K{K}_seed{s}.pt` in `outputs/models/`.
6. Experiment 1: window sweep (validation table, curves, test table).
7. Experiment 2: K sweep.
8. Choice of final configuration (with reason).
9. Final configuration, 5 seeds: the full test evaluation (Update 2 Sections 9 to 13 equivalents).
10. Experiment 3: held-out severity split (split v2, norm v2, training, the once-only test, the comparison).
11. RQ2: operator-variable tolerance horizon (Experiment 4).
12. Normal operation summary table and figure.
13. Paper figures and tables (Section 5).
14. Summary: every headline number with its source cell.

Keep outputs in the notebook. George reads the saved notebook.

---

## 5. Deliverables for the paper agent

**In `Final Update/outputs/`:** CSVs for every table.

**In `Final Update/figures/`:** paper figures as PNG (300 dpi) and PDF.
- **F1:** error after a fault vs minutes ahead, final configuration: rollout, teacher-forced, persistence, linear, one-step twin. 201 test runs, seed-averaged, 5-min line.
- **F2:** per-type heatmap of twin error ÷ persistence, same style as `Update 2/figures/memo_type_heatmap.png`.
- **F3:** E(30) and skill vs W, with seed spread.
- **F4:** E(30) vs K (5, 10, 20), with seed spread and training time.
- **F5:** held-out severity: twin vs persistence on unseen severities, plus the with/without-neighbors comparison.
- **F6:** normal-ramp error vs persistence, with the tolerance line.
- **F7:** LOCA vs SGATR example trajectories, twin vs truth vs persistence.
- **F8:** RQ2: per-variable H_eps on the operator variables, physical units, per type.

**`Final Update/Final_Update_Results.md`:**
- Every number the paper may use: value, interval or spread, n (runs × seeds), split, and source (notebook section and CSV).
- Every figure path and a one-line caption.
- The paper agent will work only from this file and the notebook, so make it complete.

**Reproducibility package** (handbook requirement, Guide 1.5 to-do):
- `README.md` at the project or repo root:
  - setup
  - data access (NPPAD commit `a8d54ed`, path `~/data/NuclearPowerPlantAccidentData`)
  - the run order of the notebooks
  - how to reproduce each central table and figure
  - hardware (RTX 4070 12 GB, run times)
- `requirements.txt` with pinned versions from the venv used (see Guide 0.4).
- Seeds, split files, norm stats and configs are already saved as CSVs; list them in the README.

**Lab-run instructions:** `Final Update/Lab_Run_Requirements.md`, adapted from `Update 2/Lab_Run_Requirements.md` with the new runtime and files, for George's lab-machine agent.

---

## 6. Compute and how to run

- **Machine:** run on **virginia**, George's lab machine (RTX 4070 12 GB), via George's lab agent. Details in `Update 2/Lab_Run_Requirements.md` and Guide 1.1.
  - Ollama must be stopped to free the GPU and **restarted afterwards** (`sudo systemctl start ollama`).
  - Use `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` and chunked validation (both already in Update 2).
- **Test first:** smoke-test locally with `SMOKE = True` before handing the notebook to the lab agent.
- **Rough estimate** (from Update 2: K10 long ran 62 to 103 epochs, about 6 to 11 min per seed; LSTM cost grows roughly with W, and with K for rollout training):

  | Experiment | Estimate |
  |---|---|
  | W sweep, 18 runs | 3 to 4 h |
  | K = 5 and 20, 6 runs | about 1 h |
  | Final configuration to 5 seeds | under 1 h |
  | Held-out split, 10 runs | 1 to 1.5 h |
  | RQ2 (inference on saved models) | minutes |
  | **Total** | **about 6 to 8 GPU hours** |

  Treat these as estimates and record the actual times.
- **Make reruns resumable:** saved models are reused, so a stopped run continues.

---

## 7. When done

- Update `Project_Guide.md`:
  - Section 1 (status).
  - Section 12 (D4 window, new K row, D1 held-out result).
  - Section 16 change-log entries, including what AI did (needed for the AI-use statement).
- Commit to the repo only when George asks. Repo: `https://github.com/georgelake2/trustworthy-horizon` (private).
  - Nextcloud is the working copy; clones are at `~/repos/trustworthy-horizon` on each machine.
  - The local clone may be behind; pull first.
  - The Update 2 slide changes from 2026-12-02/03 are not yet committed.
- Tell George which numbers changed from Update 2 and whether the main claim still holds.
