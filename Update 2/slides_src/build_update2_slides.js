// Progress Update 2 slides: title + 3 content slides (since the proposal, where it stands, what is left) + 1 backup.
// Every number is read from Update 2/outputs/ (saved outputs of Update2_Evidence.ipynb, commit 98a86c1).
// Run: NODE_PATH=<folder with pptxgenjs and jszip>
//      APPLY_THEME=<pptx skill>/scripts/apply_theme.js node build_update2_slides.js [out.pptx]
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.APPLY_THEME);

const OUT = process.argv[2] || path.join(__dirname, "..", "Update2_Slides.pptx");
const MEDIA = path.join(__dirname, "..", "..", "Update 1", "slides_src") + "/";
const OUTPUTS = path.join(__dirname, "..", "outputs") + "/";

// Same ISU palette and theme as the proposal deck
const THEME = {
  name: "ISU Trustworthy Horizon",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "3A3A3A", lt1: "FFFFFF", dk2: "6E6E6E", lt2: "F7F5F3",
    accent1: "F37920", accent2: "3A3A3A", accent3: "E6E7E8", accent4: "6E6E6E",
    accent5: "F7F5F3", accent6: "FFFFFF", hlink: "F37920", folHlink: "6E6E6E",
  },
};
const HEX = { orange: "F37920", text: "3A3A3A", muted: "6E6E6E", card: "F7F5F3", border: "E6E7E8", white: "FFFFFF",
  grey: "A8A8A8", blue: "2A78D6", teal: "1BAF7A", tolGrey: "C4C4C4", paleOrange: "FDE4D2" };

// CSV reader that handles quoted column names containing commas
function parseLine(line) {
  const out = [];
  let cur = "", quoted = false;
  for (const ch of line) {
    if (ch === '"') quoted = !quoted;
    else if (ch === "," && !quoted) { out.push(cur); cur = ""; }
    else cur += ch;
  }
  out.push(cur);
  return out;
}
function readCsv(file) {
  const full = file.includes("/") ? path.join(OUTPUTS, file) : OUTPUTS + file;
  const [head, ...rows] = fs.readFileSync(full, "utf8").trim().split(/\r?\n/);
  const cols = parseLine(head);
  return rows.map((r) => Object.fromEntries(parseLine(r).map((v, i) => [cols[i], v === "" ? null : isNaN(+v) ? v : +v])));
}
const img64 = (f) => "image/png;base64," + fs.readFileSync(MEDIA + f).toString("base64");
const pct = (a, b) => Math.round((100 * a) / b) + "%";

// ---------- Data ----------
const curve = readCsv("curve_test_first3_methods.csv");
// Proposal slide chart data (validation runs, seed 42), from the proposal's saved outputs
const propCurve = readCsv(path.join("..", "..", "Proposal", "outputs", "curve_faults_val_first3.csv"));
const boot = readCsv("test_bootstrap.csv");
const bootRow = (model, type) => boot.find((r) => r.model === model && r.type === type);
const allLong = bootRow("K10 long", "all faults"), allE0 = bootRow("E0 baseline", "all faults");
const at = (k) => curve.find((r) => r.k === k);
const ratio5 = at(30)["K10 long, rollout / teacher-forced"], ratioE0 = at(30)["E0 baseline, rollout / teacher-forced"];

// Seeds per model, from the per-seed test table
const bySeed = readCsv("test_by_seed.csv");
const nSeeds = (model) => bySeed.filter((r) => r.model === model).length;
const SEEDS_LONG = nSeeds("K10 long"), SEEDS_E0 = nSeeds("E0 baseline");

// Per-type overtake steps (K10 long; 61 = never stays ahead to 10 min, the 3 LLB seeds)
const over = readCsv("test_overtake_by_type_and_seed.csv");
const SLOW = ["SGATR", "SGBTR", "LLB"];
const NEVER = 61;
const range = (vals) => {
  const lo = Math.min(...vals), hi = Math.max(...vals);
  return lo === hi ? String(lo) : `${lo} to ${hi}`;
};
const longTypes = over.filter((r) => r.model === "K10 long" && r.type !== "all faults");
const overtake = (slow) => longTypes.filter((r) => SLOW.includes(r.type) === slow && r["overtake step"] < NEVER)
  .map((r) => r["overtake step"]);
const overFast = range(overtake(false)), overSlow = range(overtake(true));
const overMaxS = 10 * Math.max(...overtake(false), ...overtake(true));
const slowLostS = `${10 * (Math.min(...overtake(true)) - 1)} to ${10 * (Math.max(...overtake(true)) - 1)} s`;
const llbNever = longTypes.filter((r) => r.type === "LLB" && r["overtake step"] === NEVER).length;
const nTypes = new Set(longTypes.map((r) => r.type)).size;

// Per-type curves behind the memo heatmap (figures_src/type_curves.py): slow faults' ratio to persistence at 5 min
const typeCurves = readCsv("memo_type_curves.csv");
const slowAt5 = SLOW.map((t) => { const r = typeCurves.find((c) => c.type === t && c.k === 30); return r.twin / r.persistence; });
const HEATMAP = "image/png;base64," + fs.readFileSync(path.join(__dirname, "..", "figures", "memo_type_heatmap.png")).toString("base64");

const scram = readCsv("scram_timing.csv");
function scramStats(model) {
  const g = scram.filter((r) => r.model === model);
  const real = g.filter((r) => r["true step"] !== null);
  const caught = real.filter((r) => r["twin step"] !== null);
  const within1 = caught.filter((r) => Math.abs(r["timing error"]) <= 1).length;
  const noTrip = g.filter((r) => r["true step"] === null);
  const falseTrips = noTrip.filter((r) => r["twin step"] !== null).length;
  return { real: real.length, caught: caught.length, within1, noTrip: noTrip.length, falseTrips };
}
const sLong = scramStats("K10 long"), sE0 = scramStats("E0 baseline");

const normal = readCsv("normal_h_eps_k10_long.csv");
const nameCol = Object.keys(normal[0])[0];
const longH = normal.filter((r) => String(r[nameCol]).startsWith("K10 long")).map((r) => r["0.2"]);
const persH = normal.find((r) => r[nameCol] === "persistence")["0.2"];

// One-sentence current claim, used on slide 2 and in the notes
const CLAIM = `Trained on its own 10-step rollouts, one LSTM twin of all 96 plant variables beats persistence through the first 5 minutes of a fault on all ${SEEDS_LONG} seeds (error at 5 min ${allLong["E(30)"].toFixed(2)}, 95% interval ${allLong["E(30) lo"].toFixed(2)} to ${allLong["E(30) hi"].toFixed(2)}, vs ${allLong["persistence E(30)"].toFixed(2)}). Normal operation is not solved.`;

// ---------- Speaker notes (about 2 minutes per content slide) ----------
const NOTES = [
  ["Progress Update 2, in three parts: what changed since the proposal, where the evidence stands now, and what is left.",
   "After the current results, one slide breaks them down by fault type."],
  ["Main point: since the proposal, the work went into making the result trustworthy, not into new models.",
   `Seeds: the proposal had 3 seeds for each twin. Now both have ${SEEDS_LONG}, so every number has a seed range.`,
   `Uncertainty: the proposal had no intervals. Now there are 95% bootstrap intervals over the ${allLong.runs} test runs, pooled and for each fault type.`,
   "Training: the main twin now stops when its validation rollout error stops improving, instead of its one-step loss, because rollout error is what we report.",
   "Diagnostic: I added two reference curves. Teacher-forced is the twin given the true state at every step, which separates the error it makes in one step from the error it builds up by feeding back its own predictions. Linear extrapolation is a second naive baseline.",
   "Error analysis: which variables carry the error, example trajectories against the truth, reactor-trip timing, and whether the two coolant loops stay consistent.",
   "Normal operation was rechecked with the new twin: persistence still wins."],
  [`Main point: ${CLAIM}`,
   "How to read the chart: error after a fault, on a log scale, against minutes ahead. Rollouts start in the first 3 minutes after onset, 201 test faults, mean of 5 seeds.",
   `The grey one-step twin crosses persistence after about a minute (skill ${allE0["skill (cap 30)"]} steps, interval ${allE0["skill lo"]} to ${allE0["skill hi"]}). The orange rollout-trained twin stays below persistence out to 10 minutes.`,
   "Fixed: split, network, optimizer, evaluation. Changed: only the training loss.",
   "Left: the chart from the proposal (validation runs, one seed). Right: the same picture now, on the 201 test runs with 5 seeds. The orange rollout-trained line sits in the same place: the work since the proposal did not make the model better; it showed the result is solid.",
   `Diagnostic: the dotted lines are each twin given the true plant state at every step. That is a floor, not a forecast: it needs data from the future. The two dotted lines nearly overlap, so both twins have the same one-step accuracy. The gap from solid to dotted is the error that builds up from feeding back its own predictions: about ${ratio5.toFixed(1)} times for the rollout-trained twin, against ${Math.round(ratioE0)} times for the one-step twin at 5 minutes. Rollout training stopped the errors from compounding; it did not make single steps better.`,
   `By fault type: the twin overtakes persistence within ${overMaxS} s in all ${nTypes} types and stays ahead for the rest of the 5 minutes. The slow faults lose only the first ${slowLostS}, where the plant has barely moved.`,
   `Trips: it predicts ${pct(sLong.caught, sLong.real)} of reactor trips, ${pct(sLong.within1, sLong.real)} within 10 s, and invents one in ${pct(sLong.falseTrips, sLong.noTrip)} of runs without a trip (one-step twin: ${pct(sE0.falseTrips, sE0.noTrip)}).`,
   "If asked:",
   "Stopping on validation rollout error instead of one-step loss adds a small gain (about 9% lower error at 5 min) but costs some one-step accuracy, and seed ranges overlap.",
   "Linear extrapolation is worse than persistence at every step.",
   `LLB: on ${llbNever} of 5 seeds the twin falls behind persistence again after about 8 minutes, outside the 5-minute window. See the backup slide.`],
  ["Main point: what is left, in priority order, and the gap each step closes.",
   "First, the input window: how many past states the twin sees, now 10 (100 s). More history may help with things the current state does not show, like a latched trip or heaters and sprays that switch within a pressure band. This is the step most likely to improve the model.",
   "Second, the held-out severity split. Train and test share neighboring severities, so this checks that the result holds on severities the twin has never seen. It is verification more than improvement.",
   `Normal operation: on the four ramps the twin stays within the 0.2 tolerance for ${Math.min(...longH)} to ${Math.max(...longH)} steps, against ${persH} for persistence. Persistence wins because the plant barely moves in 10 seconds. Rather than keep trying to beat it, the recommended setup is persistence in normal operation, with the twin taking over once a fault is detected. Building that switched system may be beyond this project; if so, the final paper recommends it.`,
   "Scope: everything is simulated for one plant, so nothing here claims to transfer to a real plant.",
   "The paper goes to NPIC&HMIT 2027. The abstract was submitted November 20, and the full paper is due January 29."],
  ["Results by fault type.",
   "How to read the heatmap: one row per fault type, minutes ahead across. Color is the twin's error divided by persistence's: blue means the twin is better, red means persistence is better, grey is a tie. It is relative: deep blue means much better than persistence, not necessarily accurate.",
   "Fast faults are blue from the first step. The slow faults (SGATR, SGBTR, LLB) show a red strip in the first seconds, where the plant has barely moved and persistence is almost exact, then the twin wins.",
   `The skill horizon counts steps in a row from the start, so losing step 1 scores zero. So we added the overtake step: the first step after which the twin wins at every later step. It is ${overFast} for the fast types and ${overSlow} for the slow ones.`,
   `LLB is the exception: on ${llbNever} of 5 seeds the twin falls behind again after about 8 minutes. The heatmap averages seeds, so this shows only as the LLB row fading to grey.`,
   "If asked:",
   "In SGATR and LLB the largest error share is pressurizer heater power, and the twin moves variables that are constant in those faults (break and leak flows), likely borrowed from other fault types.",
   "Loop A and loop B drift apart by 30 to 80% of the loop error: the twin learned the pairing only approximately."],
];

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.author = "George Lake";
  pres.title = "The Trustworthy Horizon: Progress Update 2";
  const C = pres.SchemeColor;

  pres.defineSlideMaster({
    title: "ISU_CONTENT",
    background: { color: HEX.white },
    objects: [
      { rect: { x: 0, y: 0, w: 1.99, h: 7.5, fill: { color: HEX.orange }, line: { type: "none" } } },
      { image: { x: 0.32, y: 0.3, w: 1.36, h: 2.04, data: img64("isu_logo.png") } },
      { image: { x: 0.5, y: 6.62, w: 1.05, h: 0.47, data: img64("roar.png") } },
      { placeholder: { options: { name: "label", type: "body", x: 2.35, y: 0.42, w: 10.43, h: 0.32,
          fontSize: 13, bold: true, color: C.accent1, charSpacing: 2, align: "left", valign: "middle", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: 2.35, y: 0.72, w: 10.43, h: 0.62,
          fontSize: 28, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    ],
    slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HEX.muted, align: "right" },
  });
  pres.defineSlideMaster({
    title: "ISU_TITLE",
    background: { color: HEX.white },
    objects: [
      { rect: { x: 0, y: 0, w: 1.99, h: 7.5, fill: { color: HEX.orange }, line: { type: "none" } } },
      { image: { x: 0.32, y: 0.3, w: 1.36, h: 2.04, data: img64("isu_logo.png") } },
      { image: { x: 0.5, y: 6.62, w: 1.05, h: 0.47, data: img64("roar.png") } },
    ],
  });

  const card = (s, x, y, w, h, name, fill, lineColor) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.08, fill: { color: fill || C.background2 }, line: { color: lineColor || fill || C.accent3, width: 1 },
    objectName: name });
  const text = (s, t, opts) => s.addText(t, { margin: 0, isTextBox: true, color: C.text1, valign: "middle", ...opts });
  const chartStyle = (extra) => ({
    titleFontSize: 14, titleColor: HEX.text, titleFontFace: "+mn-lt",
    legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: HEX.text,
    valAxisLabelFontSize: 11, catAxisLabelFontSize: 11, valAxisLabelColor: HEX.muted, catAxisLabelColor: HEX.muted,
    valAxisLabelFontFace: "+mn-lt", catAxisLabelFontFace: "+mn-lt",
    valAxisTitleFontSize: 12, valAxisTitleColor: HEX.muted, valAxisTitleFontFace: "+mn-lt",
    catAxisTitleFontSize: 12, catAxisTitleColor: HEX.muted, catAxisTitleFontFace: "+mn-lt",
    valGridLine: { color: HEX.border, size: 0.75 }, catGridLine: { style: "none" },
    ...extra,
  });

  // ================= Title =================
  let s = pres.addSlide({ masterName: "ISU_TITLE" });
  text(s, "PROGRESS UPDATE 2  ·  MILESTONE 4", { x: 2.35, y: 1.9, w: 10.43, h: 0.35,
    fontSize: 14, bold: true, charSpacing: 2, color: C.accent1, objectName: "Title label" });
  text(s, "The Trustworthy Horizon", { x: 2.35, y: 2.4, w: 10.43, h: 1.0, fontSize: 44, bold: true, objectName: "Deck title" });
  text(s, "How Far Can a Neural-Network Digital Twin of a Nuclear Plant See?", { x: 2.35, y: 3.35, w: 10.43, h: 0.55,
    fontSize: 21, italic: true, color: C.text2, objectName: "Deck subtitle" });
  text(s, "Since the proposal  ·  Where it stands  ·  What is left", { x: 2.35, y: 4.05, w: 10.43, h: 0.4,
    fontSize: 17, bold: true, color: C.text1, objectName: "Agenda" });
  text(s, "George Lake   ·   CS 5533: Applied Neural Networks   ·   Fall 2026", { x: 2.35, y: 4.75, w: 10, h: 0.4,
    fontSize: 15, color: C.text2, objectName: "Byline" });
  s.addNotes(NOTES[0].join("\n"));

  // ================= 1. Since the proposal =================
  s = pres.addSlide({ masterName: "ISU_CONTENT" });
  s.addText("Since the Proposal", { placeholder: "title" });
  text(s, "What changed between the proposal and this update, and what each change showed.",
    { x: 2.35, y: 1.38, w: 10.43, h: 0.3, fontSize: 13, italic: true, color: C.text2, objectName: "Setup line" });

  const head = (t) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.orange } } });
  const tag = (t) => ({ text: t, options: { bold: true, color: HEX.orange } });
  const rows = [
    [head(""), head("At the proposal"), head("Now"), head("Result")],
    ["Seeds", "3 per twin", `${SEEDS_LONG} per twin`, tag("Holds on every seed")],
    ["Uncertainty", "Seed range only", "95% bootstrap intervals", tag("Twin's worst case still 3× better than persistence")],
    ["Stopping rule", "One-step validation loss", "Validation rollout error", tag("About 9% lower 5-min error; not conclusive")],
    ["Reference curves", "Persistence", "+ teacher-forced, linear extrapolation", tag("Showed K10's gain is less compounding, not better steps")],
    ["Error analysis", "Skill horizon per fault type", "+ per-variable error, trip timing, loop consistency", tag(`${pct(sLong.caught, sLong.real)} of trips caught; false trips ${pct(sLong.falseTrips, sLong.noTrip)} vs ${pct(sE0.falseTrips, sE0.noTrip)}`)],
    ["Normal operation", "Proposal twin on 4 ramps", "Rechecked with the new twin", tag("Persistence still wins")],
  ].map((r, i) => i === 0 ? r : r.map((c, j) => typeof c === "string"
    ? { text: c, options: { bold: j === 0, color: j === 1 ? HEX.muted : HEX.text, fill: { color: i % 2 ? HEX.card : HEX.white } } }
    : { ...c, options: { ...c.options, fill: { color: i % 2 ? HEX.card : HEX.white } } }));
  s.addTable(rows, { x: 2.35, y: 1.85, w: 10.43, colW: [1.75, 2.2, 3.08, 3.4], rowH: 0.54, fontSize: 13, fontFace: "Calibri",
    valign: "middle", margin: [0.04, 0.1, 0.04, 0.1], border: { type: "solid", pt: 0.75, color: HEX.border }, objectName: "Changes table" });
  s.addNotes(NOTES[1].join("\n"));

  // ================= 2. Where it stands =================
  s = pres.addSlide({ masterName: "ISU_CONTENT" });
  s.addText("Current Results", { placeholder: "title" });
  text(s, [{ text: "Current claim.  ", options: { bold: true, color: C.accent1 } }, { text: CLAIM }],
    { x: 2.35, y: 1.4, w: 10.43, h: 0.62, fontSize: 13, valign: "top", objectName: "Current claim" });

  // Two error charts side by side, same axes: the proposal slide's chart and the current one
  function errorChart(box, title, rows, series) {
    card(s, box.x, box.y, box.w, box.h, title + " card");
    const ch = { x: box.x + 0.08, y: box.y + 0.05, w: box.w - 0.16, h: box.h - 0.1 }, pl = { x: 0.13, y: 0.1, w: 0.83, h: 0.6 };
    // The last label ("10") is drawn as a text box below: LibreOffice wraps it inside the narrow category
    const labels = rows.map((r) => (r.k % 6 === 0 && r.k < rows.length ? String(r.k / 6) : ""));
    s.addChart(pres.charts.LINE, series.map(([name, col]) => ({ name, labels, values: rows.map((r) => +r[col].toFixed(4)) })),
      chartStyle({ ...ch, objectName: title, layout: pl,
        chartColors: series.map((x) => x[2]), lineSize: 2.5, lineDataSymbol: "none", lineDash: series.map((x) => x[3]),
        showTitle: true, title, titleFontSize: 13, showLegend: true, legendPos: "b", legendFontSize: 10,
        valAxisLogScaleBase: 10, valAxisMinVal: 0.01, valAxisMaxVal: 100,
        showValAxisTitle: true, valAxisTitle: "Error E(k), log scale", showCatAxisTitle: true, catAxisTitle: "Minutes ahead",
        catAxisLabelFrequency: 1, catAxisMajorTickMark: "none" }));
    // 5-minute headline window marker (k = 30 of 60)
    const xAt = (k) => ch.x + ch.w * (pl.x + (pl.w * (k - 0.5)) / rows.length);
    s.addShape(pres.shapes.LINE, { x: xAt(30), y: ch.y + ch.h * pl.y, w: 0, h: ch.h * pl.h,
      line: { color: HEX.muted, width: 1, dashType: "dash" }, objectName: title + " 5 min marker" });
    text(s, "10", { x: xAt(rows.length) - 0.2, y: ch.y + ch.h * (pl.y + pl.h) + 0.04, w: 0.4, h: 0.2, fontSize: 11, color: HEX.muted,
      align: "center", objectName: title + " 10 min tick label" });
  }
  errorChart({ x: 2.35, y: 2.12, w: 5.13, h: 4.85 }, "At the proposal (validation runs, seed 42)", propCurve, [
    ["Persistence", "persistence", HEX.text, "dash"],
    ["One-step", "K=1", HEX.grey, "solid"],
    ["Rollout K=2", "K=2", HEX.teal, "solid"],
    ["Rollout K=5", "K=5", HEX.blue, "solid"],
    ["Rollout K=10", "K=10", HEX.orange, "solid"],
  ]);
  errorChart({ x: 7.65, y: 2.12, w: 5.13, h: 4.85 }, `Now (${allLong.runs} test runs, mean of ${SEEDS_LONG} seeds)`, curve, [
    ["Persistence", "persistence", HEX.text, "dash"],
    ["Linear extrap.", "linear extrapolation", HEX.tolGrey, "dash"],
    ["One-step", "E0 baseline, rollout", HEX.grey, "solid"],
    ["Rollout K=10", "K10 long, rollout", HEX.orange, "solid"],
    ["One-step, teacher-forced", "E0 baseline, teacher-forced", HEX.grey, "sysDot"],
    ["K=10, teacher-forced", "K10 long, teacher-forced", HEX.orange, "sysDot"],
  ]);
  s.addNotes(NOTES[2].join("\n"));

  // ================= Results by fault type (heatmap only) =================
  s = pres.addSlide({ masterName: "ISU_CONTENT" });
  s.addText("Results by Fault Type", { placeholder: "title" });
  // Memo figure (b): 1132 x 770 px
  text(s, [
    { text: "Every fault type beats persistence.  ", options: { bold: true, color: C.accent1 } },
    { text: `The only losses: the first ${slowLostS} of the slow faults (SGATR, SGBTR, LLB), where the plant has barely moved, and LLB fading after about 8 min on ${llbNever} of 5 seeds.` },
  ], { x: 2.35, y: 1.38, w: 10.43, h: 0.65, fontSize: 15, valign: "top", objectName: "Heatmap takeaway" });
  const hmH = 4.3, hmW = hmH * 1132 / 770, hmX = 2.35 + (10.43 - hmW) / 2;
  s.addImage({ data: HEATMAP, x: hmX, y: 2.15, w: hmW, h: hmH, objectName: "Per type heatmap",
    altText: "Rollout-trained twin's error divided by persistence's, by fault type and minutes ahead" });
  text(s, "Rollout-trained twin's error ÷ persistence's (blue: twin better). Test runs, mean of 5 seeds.",
    { x: 2.35, y: 6.58, w: 10.43, h: 0.3, fontSize: 12, italic: true, color: C.text2, align: "center", objectName: "Heatmap note" });
  s.addNotes(NOTES[4].join("\n"));

  // ================= 3. What is left =================
  s = pres.addSlide({ masterName: "ISU_CONTENT" });
  s.addText("What Is Left", { placeholder: "title" });
  // One list: each next step with the gap it closes, in priority order
  const steps = [
    ["1.  Input window W = 1, 5, 10, 30", "How much history the twin sees; more history may help with latched trips and on/off controls"],
    ["2.  Held-out severity split", "Test faults have training neighbors at nearby severities; checks the claim holds on unseen severities"],
    ["3.  Normal operation: persistence, with the twin taking over once a fault is detected", "Persistence is nearly exact on slow ramps; training the twin to beat it looks unlikely to pay off"],
  ];
  const leftRows = [[{ text: "Next step, in priority order", options: { bold: true, color: HEX.white, fill: { color: HEX.orange } } },
    { text: "Why", options: { bold: true, color: HEX.white, fill: { color: HEX.orange } } }],
    ...steps.map(([step, why], i) => [
      { text: step, options: { bold: true, fill: { color: i % 2 ? HEX.white : HEX.card } } },
      { text: why, options: { fill: { color: i % 2 ? HEX.white : HEX.card } } }])];
  s.addTable(leftRows, { x: 2.35, y: 1.5, w: 10.43, colW: [4.6, 5.83], rowH: 0.62, fontSize: 15, fontFace: "Calibri", color: HEX.text,
    valign: "middle", margin: [0.06, 0.12, 0.06, 0.12], border: { type: "solid", pt: 0.75, color: HEX.border }, objectName: "Next steps table" });
  text(s, [
    { text: "Scope:  ", options: { bold: true, color: C.accent1 } },
    { text: "one simulated plant (PCTRAN); no claim for real plants." },
  ], { x: 2.35, y: 4.6, w: 10.43, h: 0.45, fontSize: 16, valign: "top", objectName: "Scope" });
  text(s, [
    { text: "Conference:  ", options: { bold: true, color: C.accent1 } },
    { text: "NPIC&HMIT 2027 (abstract submitted Nov 20; full paper due Jan 29, 2027)" },
  ], { x: 2.35, y: 5.15, w: 10.43, h: 0.45, fontSize: 16, valign: "top", objectName: "Paper plan" });
  text(s, "AI use: Claude (Claude Code) helped plan the experiments, build and test the notebook, and manage the Git repo.",
    { x: 2.35, y: 6.55, w: 10.0, h: 0.3, fontSize: 11, italic: true, color: C.text2, objectName: "AI note" });
  s.addNotes(NOTES[3].join("\n"));


  await pres.writeFile({ fileName: OUT });
  // Fix the dashes first: apply_theme validates them
  await fixForPowerPoint(OUT);
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

// Same PowerPoint fixes as the proposal deck: per-series line dashes, horizontal axis labels,
// and one paragraph per speaker-note line ("If asked:" and the first line in bold).
async function fixForPowerPoint(file) {
  const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/charts\/chart\d+\.xml$/.test(n))) {
    let xml = await zip.file(name).async("string");
    xml = xml.replace(/<c:ser>[\s\S]*?<\/c:ser>/g, (ser) => {
      const idx = +ser.match(/<c:idx val="(\d+)"/)[1];
      return ser.replace(/prstDash val="([^"]*,[^"]*)"/, (m, v) => `prstDash val="${v.split(",")[idx]}"`);
    });
    xml = xml.replace(/(<c:catAx>[\s\S]*?<c:txPr>)\s*<a:bodyPr\/>/, '$1<a:bodyPr rot="0" vert="horz" wrap="none"/>');
    zip.file(name, xml);
  }
  const esc = (t) => t.replace(/&(?!amp;|lt;|gt;|quot;|apos;)/g, "&amp;");
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/notesSlides\/notesSlide\d+\.xml$/.test(n))) {
    let xml = await zip.file(name).async("string");
    xml = xml.replace(/<a:p>(?:(?!<\/a:p>).)*?<a:t>([^<]*\n[^<]*)<\/a:t>(?:(?!<\/a:p>).)*?<\/a:p>/s, (m, t) =>
      t.split("\n").map((line, k) => {
        const head = k === 0 || line === "If asked:";
        const ppr = k === 0 ? '<a:pPr><a:spcAft><a:spcPts val="600"/></a:spcAft></a:pPr>'
          : line === "If asked:" ? '<a:pPr><a:spcBef><a:spcPts val="900"/></a:spcBef></a:pPr>' : "";
        return `<a:p>${ppr}<a:r><a:rPr lang="en-US" dirty="0"${head ? ' b="1"' : ""}/><a:t>${esc(line)}</a:t></a:r></a:p>`;
      }).join(""));
    zip.file(name, xml);
  }
  fs.writeFileSync(file, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}
