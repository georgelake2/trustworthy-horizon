# Update 2 Talk Prep

All numbers come from `Update2_Evidence.ipynb` outputs and the submitted Update 2 memo. Ranges are min to max over seeds; brackets are 95% bootstrap intervals.

Terms used throughout:
- E(30) is the error 5 minutes ahead (30 steps of 10 s).
- Skill horizon is the number of steps in a row that beat persistence, capped at 30.
- "One-step twin" (E0) is trained on one-step loss; "rollout-trained twin" (K10) is trained on 10-step rollouts of its own predictions.

---

## Slide 2: Since the Proposal

### Seeds
- **Before:** 3 seeds per twin (42, 1, 2) for both the one-step twin and the proposal's rollout-trained twin.
- **Now:** 5 seeds per twin (added 3 and 4).
  - The one-step twin got the 2 extra seeds.
  - The new main twin ("K10 long") was trained from scratch on all 5.
  - Training ran on the lab GPU (RTX 4070), about 6 to 11 minutes per rollout-trained seed.
- **Why:**
  - With 3 seeds, a min-to-max range rests on very little.
  - Update 2 asks for evidence that the result is reliable, not one lucky run.
- **Improvement:**
  - **Result held on every seed.** The rollout-trained twin beats persistence at all 30 steps on all 5 seeds. E(30) per seed ranges from 0.152 to 0.188.
  - **One-step twin is fragile across seeds.** Skill horizon 4 to 8 steps; E(30) 1.32 to 3.54. At 50 steps (every start point) its error ranges from 3.5 to 11.7, while the rollout-trained twin stays at 0.21 to 0.23.
  - **Stability is a second argument for rollout training.** It is more accurate and also far more repeatable.

### Uncertainty
- **Before:** only the min-to-max range over seeds; no intervals.
- **Now:** 95% bootstrap intervals.
  - Average each test run's error curve over the 5 seeds.
  - Resample the 201 whole test runs with replacement, 2,000 times.
  - Recompute E(k) and the skill horizon each time, and take the middle 95%.
  - Done pooled and for each of the 10 fault types (17 to 22 runs per type).
- **Why:**
  - Seed ranges only show variation from training.
  - The bootstrap shows whether the result depends on which particular faults ended up in the test set.
  - Resampling whole runs (not single time steps) respects that steps within a run are correlated.
- **Improvement:**
  - **Twin's worst case is still 3 times better than persistence.** E(30) is 0.169 [0.144, 0.197] against 0.590 for persistence, so even the top of the twin's interval (0.197) is a third of persistence's error. (The interval is on the twin's number only; persistence and the difference were not bootstrapped.) The skill horizon is 30 [30, 30], against 6 [5, 7] for the one-step twin.
  - **Every fault type, on its own, beats persistence at 5 minutes.** Even the upper end of each type's interval is below persistence. Widest: LR, 0.36 [0.19, 0.56] vs 0.84. Closest: LLB, 0.084 [0.068, 0.103] vs 0.131.
  - **Test matches validation.** Test values are within a few percent of validation, so the test was not a lucky draw.

### Stopping rule
- **Before:** the proposal's K=10 twin.
  - Training stopped on one-step validation loss, with a 150-epoch ceiling.
  - It ran 131, 132 and 150 epochs, so one seed hit the ceiling.
  - That suggested it might be undertrained.
- **Now:** "K10 long" stops on validation rollout error.
  - The score is the 10-step rollout error on validation faults, checked every epoch.
  - It stops after 20 epochs without improvement, with a 300-epoch ceiling.
  - Same split, network, optimizer, batch and rollout length K = 10; only the stopping rule changed.
- **Why:**
  - Rollout error is the number we report, so it should pick the model.
  - Stopping on one-step loss picks the model that is best at a task we do not evaluate.
- **Improvement:** small and not conclusive.
  - **E(30) slightly lower.** Went from 0.185 to 0.169 (about 9% lower).
  - **One-step error higher.** Rose from 0.100 to 0.116 (16% higher).
  - **Seed ranges overlap**, so the difference may not be real.
  - **It trained fewer epochs, not more.** Best rollout score at epochs 42 to 83, stopped at 62 to 103. The rollout score flattens after about 20 epochs while one-step loss keeps falling, which is why the old rule ran so long. So "train longer" turned out to be the wrong idea; "stop on the right score" is the actual change.

### Reference curves
- **Before:** persistence only ("nothing changes": predict the last known state).
- **Now:** two more reference curves.
  - **Teacher-forced:** the same twin, but given the true plant state at every step instead of its own previous prediction. It is a floor, not a forecast, because it uses data from the future.
  - **Linear extrapolation:** continue the last 10-second change in a straight line. A second naive baseline.
- **Why:**
  - Teacher-forced separates two error sources: the error made in a single step, and the error that builds up from feeding back predictions.
  - Without it, we could not say why rollout training helps.
  - Update 2 asks for a diagnostic.
- **Improvement:** it explains the main result.
  - **Same one-step accuracy.** Both twins' teacher-forced curves nearly overlap.
  - **Very different compounding.** Rollout error divided by teacher-forced error:

    | Time ahead | Rollout-trained twin | One-step twin |
    |---|---|---|
    | 1 min (6 steps) | 1.7 | 5.7 |
    | 5 min (30 steps) | 3.9 | 56 |
    | 10 min (60 steps) | 3.8 | 124 |

  - **Conclusion:** rollout training stopped errors from compounding; it did not make single steps better. The rollout-trained twin's ratio levels off near 4 after about 3 minutes, while the one-step twin's keeps growing.
  - **Linear extrapolation loses to persistence at every step.** E(1) 0.24 vs 0.15, E(30) 5.4 vs 0.59. Persistence is the harder baseline.

### Error analysis
- **Before:** only the skill horizon per fault type.
- **Now:** four checks on the rollout-trained twin.
  - Error by variable.
  - Trajectories plotted against the truth.
  - Reactor-trip timing.
  - Consistency between the two coolant loops.
- **Why:**
  - One averaged number hides where and how the twin fails.
  - Update 2 asks for error analysis.
  - Trips and loop symmetry are physical checks that an operator would notice.
- **What it showed:**
  - **Reactor trips.**
    - Setup: a trip is the first step with core power below 20%. One 10-minute rollout per test run from fault onset: 107 runs with a trip, 94 without, times 5 seeds.
    - Results: the rollout-trained twin catches 96% of real trips (one-step 90%), and gets 80% within 10 s (one-step 61%). It invents a trip in 6% of runs without one (one-step 59%).
    - Weak spot: SLBIC trips come a median 15 s late.
  - **Which variables carry the error.**
    - LOCA: two spiky variables, building release rate (STRB) and leak flow (WLR), carry 46% of the squared error at 10 steps.
    - SGATR and LLB: the largest share is pressurizer heater power (38% and 16%). The twin also moves variables that are constant in those faults (break and leak flows), likely borrowed from other fault types it saw in training.
  - **Loop consistency.**
    - PCTRAN lumps two of the plant's three loops into loop B. So in the data, loop B is exactly 2 times loop A for flows and SG heat removal, and equal to loop A for temperatures, SG pressure and SG level.
    - The twin's gap from that rule is 30 to 80% of its error on loop B, and grows from 10 to 30 steps. It learned the pairing only roughly.
  - **New metric: the overtake step.**
    - Why it was needed: the skill horizon counts steps in a row from the start, so a twin that loses step 1 scores 0 even if it wins every step after. That made the slow faults (SGATR, SGBTR, LLB) look like total failures.
    - What it is: the first step after which the twin beats persistence at every later step.
    - Results: 1 to 2 for fast faults, 2 to 4 for slow faults.

### Normal operation
- **Before:** the proposal's twin on the 4 power ramps (80 to 100%, 100 to 80%, 70 to 90%, 90 to 70%). Scored by H at tolerance 0.2: the number of steps the error stays at or below 0.2, out to 180 steps (30 min).

  | Model | Steps within 0.2 |
  |---|---|
  | Proposal K=10 twin | 61 |
  | Faults-only control (8 more epochs on faults) | 92 |
  | Fine-tuned with 3 ramps | 91 |
  | Persistence | 180 (never leaves the tolerance) |

- **Now:** rechecked with the new twin.
  - The 5 seeds stay within 0.2 for 59, 71, 75, 63 and 66 steps.
  - Linear extrapolation lasts 24.
- **Why:** to see whether the better fault twin also helps in normal operation, since the proposal question covers both.
- **Improvement:** none.
  - **Persistence still wins.** It never leaves the tolerance in 30 minutes, because during a slow ramp the plant barely moves in 10 s.
  - **The new twin is no better than the proposal twin.** It is worse than the faults-only control, so the best fault model is not the best normal model.
  - **This is now a measured limitation, not a gap in testing.**

---

## Slide 3: Current Results

- **Main result:** trained on its own 10-step rollouts, one LSTM twin of all 96 plant variables beats persistence through the first 5 minutes of a fault on all 5 seeds.
- **Headline numbers:**
  - Skill horizon is 30 of 30 steps, against about 1 minute (6 steps) for the one-step twin.
  - E(30) is 0.17 [0.14, 0.20], against 0.59 for persistence and 2.52 for the one-step twin.
- **Why it works:** rollout error is only 3.9 times one-step error, against 56 times for the one-step twin. The gain comes from less compounding, not from better single steps.
- **By fault type:** the twin overtakes persistence within 40 s in all 10 types and stays ahead for the rest of the 5 minutes. Slow faults (SGATR, SGBTR, LLB) lose only the first 10 to 30 s, where persistence is nearly exact.
- **Trips:** catches 96% of reactor trips, 80% within 10 s. False trips in 6% of runs, against 59% for the one-step twin.
- **Caveats:**
  - On 3 of 5 seeds, LLB falls behind persistence again after about 8 minutes, which is outside the 5-minute window.
  - Normal operation is not solved: persistence wins on all 4 ramps.
- **Fixed vs. changed:** the split, network, optimizer and evaluation are the same. Only the training loss changed.

---

## Slide 4: Results by Fault Type

- **What it shows:** one row per fault type, minutes ahead across. Color = the twin's error divided by persistence's; blue means the twin is better, red means persistence is better.
- **Fast faults** (LOCA, LOCAC, RW, FLB, LR, RI, SLBIC): blue from the first step.
- **Slow faults** (SGATR, SGBTR, LLB): a thin red strip in the first 10 to 30 s, where the plant has barely moved and persistence is nearly exact; then blue.
- **LLB** fades toward grey after about 8 minutes: on 3 of 5 seeds the twin falls behind again (the heatmap averages seeds, so it shows only as fading).
- **What's new here:** the pooled result on the previous slide could hide a type where the twin fails. This shows it holds in every type, and that the only losses are the first seconds of slow faults.
- **Reminder:** it's relative. Deep blue means much better than persistence, not necessarily accurate.

---

## Slide 5: What Is Left

### Next steps, in priority order (each with the gap it closes)
1. **Input window W = 1, 5, 10, 30.**
   - **What it is:** how many past states the twin sees. Now W = 10 (100 s of history). W = 1 is the current state only; W = 30 is 5 minutes.
   - **Why first:** it is the step most likely to improve the model. Some behavior can't be read from the current state alone: a scram stays latched, and pressurizer heaters and sprays switch on and off within a pressure band. More history may help with those. It is also one of the proposal's controlled factors, not yet run.
   - **Catch with W = 30:** forecasts start 10 to 180 s after the fault, and there are only about 110 s of steady data before it, so early starts don't have 30 real past states. Either pad with copies of the steady state or use later starts only; decide before running.

2. **Held-out severity split** (train on low and middle severities, test on the highest).
   - **Gap:** train and test faults have neighboring severities, so the current test may reward interpolation. Real faults will not match training severities, so this is the biggest threat to the claim.
   - **Why second:** it is verification more than improvement. If the result survives, the claim gets much stronger; if not, that is the most important thing to know.
3. **Normal operation: persistence, with the twin taking over once a fault is detected.**
   - **Gap:** persistence still wins on all 4 ramps. On slow ramps it is nearly exact (within tolerance for the full 30 minutes, against 59 to 75 steps for the twin). The proposal pilot that fine-tuned with 3 ramps reached 91 steps, about the same as the faults-only control (92). With only 4 ramps in the data, more training or seeds is unlikely to close the gap.
   - **Why this instead of more training:** the twin's job is faults; in normal operation, "nothing changes" is already the right forecast.
   - **If asked whether you'll build it:** it needs a fault detector plus the hand-off, which may be beyond this project. If it isn't built, the final paper recommends this configuration.
### Scope
All data are from one simulated plant (PCTRAN). That can't be fixed in this project; it is a limit to state, not an experiment to run.

### Conference
- **Venue:** NPIC&HMIT 2027, May 9 to 13, 2027, Salt Lake City. The proposal planned NPIC&HMIT 2029; you switched to 2027 on Nov 15 (reason not recorded in the notes; fill it in).
- **Abstract:** 1 page, track 1h, submitted Nov 20, carrying the 5-seed Update 2 numbers.
- **Dates:** notification Dec 4; full paper (up to 10 pages) due Jan 29, 2027.
