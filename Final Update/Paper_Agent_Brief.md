# Paper Agent Brief

**For:** the agent that helps George write the final paper, after the Final Update notebook is finished.

**Written:** 2026-12-03. Check `Project_Guide.md` Section 1 for anything newer.

---

## 1. Two papers from one study

| | Course final paper (CS 5533, Milestone 5) | NPIC&HMIT 2027 full paper |
|---|---|---|
| Due | Finals week; exact date announced on Moodle/Canvas (ask George) | Jan 29, 2027 (abstract accepted, 2026-12-05) |
| Length | About 10 single-column or 5 two-column pages, excluding references and appendices; a conference template is encouraged | Up to 10 pages, ANS format (full-paper template *unverified*; check the ANS meeting page) |
| Extras | Reproducibility package; 15-min talk + 5-min Q&A (Milestone 6) | In-person presentation (poster track 1h, Digital Twins); George is undecided on attending |
| Rules | `CS_5533_Graduate_Research_Project_Handbook.docx.pdf`, Milestone 5 (structure and rubric below) | https://www.ans.org/meetings/npichmitisofic2027/ |

**Suggested approach:** write the course paper in a format that converts easily to the ANS template, then adapt it. Confirm with George.

### Handbook required structure (Milestone 5)
1. Abstract: question, method, principal result, conclusion.
2. Introduction: problem, motivation, research question, contribution, careful preview of findings.
3. Related Work: synthesis of the closest literature and how this study relates.
4. Methodology:
   - data provenance and splits
   - preprocessing
   - baseline and NN methods
   - training details
   - experimental design
   - metrics
   - controls
   - uncertainty procedures
5. Results and Analysis:
   - central results and interpretation
   - error analysis
   - diagnostics and ablations
   - limitations, threats to validity, alternative explanations
6. Conclusion: strongest defensible takeaway, next steps.
7. Reproducibility and AI-Use statements.
8. References, verified.

**Key expectation:** "Do not hide unsuccessful experiments." Figures need informative captions, units, sample sizes and uncertainty.

### Rubric (100 points)

| Criterion | Points |
|---|---|
| Framing and related work | 15 |
| Methodology and reproducibility | 20 |
| Results and evidence | 25 |
| Analysis and limitations | 20 |
| Writing, figures and references | 15 |
| Research integrity and disclosure | 5 |

---

## 2. Read first

1. `Project_Guide.md`:
   - Section 0: rules. Never fabricate; every number must come from a notebook output or a cited source.
   - Section 1: status.
   - Section 12: decisions.
   - Section 16: change log, which records AI help for the AI-use statement.
2. `Final Update/Final_Update_Results.md`: **the source of every final number and figure.** It is written by the notebook agent; if it does not exist yet, the programming is not finished.
3. `Final Update/Final_Update.ipynb`: the final experiments, with Analysis cells.
4. `Proposal/Proposal.tex`: question, motivation, related work, method, references. The best starting text for the Introduction, Related Work and Methodology.
5. `Update 2/Update2_Memo.tex` and `Update 2/Update2_Evidence.ipynb`: the Update 2 evidence (5 seeds, bootstrap, error analysis).
6. `Update 2/Update2_Talk_Prep.md`: plain-language explanations of each result, agreed with George.
7. `NPICHMIT 2027/NPICHMIT2027_Abstract_GLake.pdf`: the submitted abstract. See the mismatches in Section 5.
8. `Literature/references.bib` (29 entries), `Literature/Annotated_Bibliography.md`, `Literature/papers/`.

---

## 3. The story (as agreed with George)

**Question** (from the proposal): how long does a neural-network digital twin of a PWR plant stay accurate when it is run recursively on its own predictions, and which training and input choices extend that horizon?

- **Problem:** recent PCTRAN/NPPAD forecasting studies avoid recursive use because of error accumulation, without measuring it. This study measures it.
- **Setup:**
  - NPPAD: 1,217 PCTRAN runs, 96 variables at 10 s.
  - One LSTM twin of all 96 variables.
  - Rollouts started in the first 3 min after a fault.
  - Compared with persistence, linear extrapolation, and its own teacher-forced error.
- **Main result:** training on its own 10-step rollouts turns a twin that beats persistence for about 1 minute into one that beats it for the whole 5-minute window. It does this by slowing error accumulation, not by improving single steps. Both twins have nearly the same teacher-forced error.
- **RQ2 (added back 2026-12-05):** how long the twin stays within a fixed tolerance, in physical units, on the variables an operator acts on during the first minutes of a fault. RQ1 = beats persistence (relative); RQ2 = accurate enough to trust (absolute). Results come from Final Update Experiment 4.
- **Robustness:**
  - 5 seeds.
  - Bootstrap over test runs.
  - Every fault type, on its own, beats persistence at 5 min.
  - The Final Update adds the held-out severity test (unseen severities), the input-window sweep and K = 20.
- **Error analysis:**
  - Slow faults lose the first 10 to 30 s, where persistence is nearly exact.
  - A few spiky variables carry most of the error.
  - Pressurizer heater power dominates the slow-fault error.
  - Trips: 96% caught, 80% within 10 s, 6% false.
  - Loop symmetry is learned only roughly.
- **Normal operation:**
  - Persistence wins on slow ramps, and training does not close the gap.
  - **George's decision (2026-12-03):** recommend persistence in normal operation, with the fault twin taking over once a fault is detected. This is presented as the recommended configuration, not implemented (confirmed 2026-12-05), as a side note rather than a main focus.
- **Honest framing George wants:** the post-proposal work did not really improve the model (the stopping rule gave about 9% lower error, within noise). It made the result trustworthy and showed where the twin fails.
- **Horizon choice:** 5 minutes is the fault headline; 10 minutes is a margin check. Instructor feedback at Update 1 was that forecasting far ahead in a fault is not needed. No 30-minute fault rollouts.

### Failures and negative results to include (the handbook requires them)
- Log scaling of 9 spiky variables (proposal E1): skill 7 to 20 on validation, but not adopted. Check the reason in `Proposal/Model_Experiments.ipynb`.
- Dropping onset windows (E2): made it worse.
- Linear extrapolation is worse than persistence at every step.
- Normal operation: no twin beats persistence. Fine-tuning with 3 ramps (91 steps) is about equal to the faults-only control (92), against 180 for persistence.
- The stopping-rule change gave no conclusive gain.
- LLB falls behind persistence again after about 8 min on 3 of 5 seeds.
- Any Final Update result that fails, especially the held-out severity test.

---

## 4. George's preferences

- Plain, terse writing.
- **No em dashes.**
- Explain for a technically informed reader who did not attend the talks.
- Plain notation in chat, such as E(k), H_eps. LaTeX is fine in the paper itself.
- When George asks for a narrow change, change only that.
- AI use must be disclosed in the paper. The guide's change log records which steps Claude did: planning, code, notebooks, analysis wording, literature search, slides. Draft the statement from it and have George confirm.
- Citations: verify every one against the PDF in `Literature/papers/` or the primary source. Do not add a citation you have not checked.
- George reviews and decides. Ask before changing the research question, claims or scope.

---

## 5. Open issues to settle with George before drafting

1. **Abstract mismatches: settled 2026-12-05 (George).** The abstract was accepted.
   - RQ2 (operator-variable tolerance horizon during a fault): **delivered.** It is back in scope and in the Final Update notebook (Experiment 4).
   - Switched system ("a normal-operation twin or persistence until an anomaly is detected, then the fault twin"): **not built.** Reword it in the full paper as the recommended configuration if implemented, a side note, not a main focus.
2. **Exact course paper and presentation dates** (Canvas/Moodle).
3. **NPIC&HMIT attendance.** Abstract accepted (George, 2026-12-05). Registration is about $1,000 to $1,200 and George was hesitant.
4. **Template:** ANS full-paper template for NPIC&HMIT (not yet downloaded), and which template to use for the course paper.
5. **Reproducibility package:** the notebook agent produces the README and `requirements.txt`. Confirm the repo link to cite (`https://github.com/georgelake2/trustworthy-horizon`, currently private).

---

## 6. Where things are

| Item | Path |
|---|---|
| Project guide (status, decisions, change log) | `Project_Guide.md` |
| Final results and figures | `Final Update/Final_Update_Results.md`, `Final Update/figures/` |
| Update 2 figures | `Update 2/figures/` (`memo_rollout_vs_teacher_forced.png`, `memo_type_heatmap.png`, ...) |
| Proposal figures and LaTeX | `Proposal/figures/`, `Proposal/Proposal.tex` |
| Bibliography | `Literature/references.bib` |
| Course handbook | `CS_5533_Graduate_Research_Project_Handbook.docx.pdf` |
| Data | `~/data/NuclearPowerPlantAccidentData` (NPPAD, commit `a8d54ed`), cite [Qi2022NPPAD] |
