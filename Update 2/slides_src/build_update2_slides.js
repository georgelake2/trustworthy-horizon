// Progress Update 2 slides (title + 3 content slides), in the ISU style of the proposal deck.
// Every number is read from Update 2/outputs/ (saved outputs of Update2_Evidence.ipynb, commit 98a86c1).
// Run: NODE_PATH=<folder with pptxgenjs, react, react-dom, react-icons, sharp, jszip>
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
  grey: "A8A8A8", blue: "2A78D6", tolGrey: "C4C4C4" };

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
  const [head, ...rows] = fs.readFileSync(OUTPUTS + file, "utf8").trim().split(/\r?\n/);
  const cols = parseLine(head);
  return rows.map((r) => Object.fromEntries(parseLine(r).map((v, i) => [cols[i], v === "" ? null : isNaN(+v) ? v : +v])));
}
const img64 = (f) => "image/png;base64," + fs.readFileSync(MEDIA + f).toString("base64");
const pct = (a, b) => Math.round((100 * a) / b) + "%";

// ---------- Data ----------
const curve = readCsv("curve_test_first3_methods.csv");
const boot = readCsv("test_bootstrap.csv");
const bootRow = (model, type) => boot.find((r) => r.model === model && r.type === type);
const allLong = bootRow("K10 long", "all faults"), allE0 = bootRow("E0 baseline", "all faults");
const at = (k) => curve.find((r) => r.k === k);
const ratio5 = at(30)["K10 long, rollout / teacher-forced"], ratioE0 = at(30)["E0 baseline, rollout / teacher-forced"];

const over = readCsv("test_overtake_by_type_and_seed.csv");
const TYPES = ["FLB", "LOCA", "LOCAC", "LR", "RI", "RW", "SLBIC", "SGATR", "SGBTR", "LLB"];
const NEVER = 61;
const range = (vals) => {
  const lo = Math.min(...vals), hi = Math.max(...vals);
  return lo === hi ? String(lo) : `${lo} to ${hi}`;
};
function typeRow(t) {
  const e0 = over.filter((r) => r.model === "E0 baseline" && r.type === t);
  const k10 = over.filter((r) => r.model === "K10 long" && r.type === t);
  const skill = k10.map((r) => r["skill (cap 30)"]);
  const at30 = skill.filter((v) => v === 30).length;
  const skillText = at30 === k10.length ? "30 (all 5)" : at30 === 0 ? "0 (all 5)" : `30 on ${at30} of 5`;
  const ov = k10.map((r) => r["overtake step"]);
  const reached = ov.filter((v) => v < NEVER);
  // Seeds that never stay ahead (LLB): the separate check found they first win at step 3 or 4 (footnote)
  const ovText = reached.length === ov.length ? range(ov)
    : `${range(reached)} on ${reached.length} seeds; 3 to 4 * on ${ov.length - reached.length}`;
  return [t, range(e0.map((r) => r["skill (cap 30)"])), skillText, ovText];
}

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

// ---------- Speaker notes (about 2 minutes per content slide) ----------
const NOTES = [
  ["Progress Update 2: what the evidence now supports, and what it does not.",
   "Since the proposal: the main twin was retrained with 5 seeds, every result has seed ranges and bootstrap intervals, and there is a full error analysis."],
  [`Main point: training the same network on its own 10-step rollouts is the change that matters. It beats persistence for the whole 5-minute fault window on all 5 seeds.`,
   "How to read the chart: error after a fault, on a log scale, against minutes ahead. Rollouts start in the first 3 minutes after onset, 201 test faults.",
   `The grey one-step twin crosses persistence after about a minute (skill ${allE0["skill (cap 30)"]} steps, interval ${allE0["skill lo"]} to ${allE0["skill hi"]}). The orange rollout-trained twin stays below persistence out to 10 minutes.`,
   `Fixed: split, network, optimizer, evaluation. Changed: only the training loss.`,
   `Diagnostic: the dotted line is the same twin given the true history every step (teacher-forced). The gap is the cost of feeding back its own predictions: it levels off at about ${ratio5.toFixed(1)} times, against ${Math.round(ratioE0)} times for the one-step twin at 5 minutes. Both have the same one-step accuracy; rollout training made the predictions stable, not better.`,
   "If asked:",
   "Stopping on validation rollout error instead of one-step loss adds a small gain (about 9% lower error at 5 min) but costs some one-step accuracy, and seed ranges overlap.",
   "Linear extrapolation is worse than persistence at every step."],
  ["Main point: the per-type failures are not what they looked like in the proposal.",
   "The skill horizon counts steps in a row from the start, so losing step 1 scores zero. The slow faults (LLB, SGATR, SGBTR) lose only the first 1 to 3 steps, where persistence is almost exact, then the twin wins.",
   "So we added the overtake step: the first step after which the twin wins at every later step. It is 1 for most types and 2 to 4 for the slow faults.",
   "LLB is the exception: on 3 seeds the twin falls behind again after about 8 minutes.",
   `Trips: it predicts ${pct(sLong.caught, sLong.real)} of reactor trips, ${pct(sLong.within1, sLong.real)} within 10 s, and invents one in ${pct(sLong.falseTrips, sLong.noTrip)} of runs without a trip (one-step twin: ${pct(sE0.falseTrips, sE0.noTrip)}).`,
   `Normal operation is still unsolved: within the 0.2 tolerance for ${Math.min(...longH)} to ${Math.max(...longH)} steps against ${persH} for persistence.`,
   "If asked:",
   "In SGATR and LLB the largest error share is pressurizer heater power, and the twin moves variables that are constant in those faults (break and leak flows), likely borrowed from other fault types.",
   "Loop A and loop B drift apart by 30 to 80% of the loop error: the twin learned the pairing only approximately."],
  ["Main point: what is not yet established, the plan, and the decision I need help with.",
   "The biggest threat is that train and test share neighboring severities. The held-out severity test is first in the plan.",
   "The question: persistence wins in normal operation because the plant barely moves. Should the paper claim faults only and report normal operation as a negative result, or should the remaining weeks go to a twin trained with the ramps?"],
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
  text(s, "What the evidence supports, and what it does not", { x: 2.35, y: 3.35, w: 10.43, h: 0.55,
    fontSize: 21, italic: true, color: C.text2, objectName: "Deck subtitle" });
  text(s, "George Lake   ·   CS 5533: Applied Neural Networks   ·   November 19, 2026", { x: 2.35, y: 4.4, w: 10, h: 0.4,
    fontSize: 15, color: C.text2, objectName: "Byline" });
  s.addNotes(NOTES[0].join("\n"));

  // ================= 1. Controlled comparison + diagnostic =================
  s = pres.addSlide({ masterName: "ISU_CONTENT" });
  s.addText("EVIDENCE  ·  CONTROLLED COMPARISON", { placeholder: "label" });
  s.addText("Rollout Training Holds the Whole 5-Minute Fault Window", { placeholder: "title" });
  text(s, "201 test faults, rollouts started in the first 3 min after onset. Only the training loss differs between the two twins.",
    { x: 2.35, y: 1.38, w: 10.43, h: 0.3, fontSize: 13, italic: true, color: C.text2, objectName: "Setup line" });

  const labels = curve.map((r) => (r.k % 6 === 0 ? String(r.k / 6) : ""));
  const series = [
    ["Persistence", "persistence", HEX.text, "dash"],
    ["Linear extrapolation", "linear extrapolation", HEX.tolGrey, "dash"],
    ["One-step twin, rollout", "E0 baseline, rollout", HEX.grey, "solid"],
    ["Rollout-trained twin, rollout", "K10 long, rollout", HEX.orange, "solid"],
    ["Rollout-trained twin, teacher-forced", "K10 long, teacher-forced", HEX.blue, "sysDot"],
  ];
  card(s, 2.35, 1.8, 6.9, 4.55, "Chart card");
  const ch = { x: 2.45, y: 1.86, w: 6.7, h: 4.43 }, pl = { x: 0.11, y: 0.11, w: 0.69, h: 0.6 };
  s.addChart(pres.charts.LINE, series.map(([name, col]) => ({ name, labels, values: curve.map((r) => +r[col].toFixed(4)) })),
    chartStyle({ ...ch, objectName: "Error chart", layout: pl,
      chartColors: series.map((x) => x[2]), lineSize: 2.5, lineDataSymbol: "none", lineDash: series.map((x) => x[3]),
      showTitle: true, title: "Error after a fault (test runs, mean of 5 seeds)", showLegend: true, legendPos: "b",
      valAxisLogScaleBase: 10, valAxisMinVal: 0.01, valAxisMaxVal: 100,
      showValAxisTitle: true, valAxisTitle: "Error E(k), log scale", showCatAxisTitle: true, catAxisTitle: "Minutes ahead",
      catAxisLabelFrequency: 1, catAxisMajorTickMark: "none" }));
  // 5-minute headline window marker (k = 30 is category 30 of 60)
  const xAt = (k) => ch.x + ch.w * (pl.x + (pl.w * (k - 0.5)) / curve.length);
  const yAt = (v) => ch.y + ch.h * (pl.y + (pl.h * (2 - Math.log10(v))) / 4);
  s.addShape(pres.shapes.LINE, { x: xAt(30), y: ch.y + ch.h * pl.y, w: 0, h: ch.h * pl.h,
    line: { color: HEX.muted, width: 1, dashType: "dash" }, objectName: "5 min marker" });
  text(s, "5-min headline", { x: xAt(30) + 0.05, y: ch.y + ch.h * pl.y + 0.02, w: 1.3, h: 0.22, fontSize: 10, color: C.text2, objectName: "5 min label" });
  // End-of-line labels for the three lines the talk is about
  const last = curve[curve.length - 1];
  [["One-step", last["E0 baseline, rollout"], HEX.grey], ["Persistence", last["persistence"], HEX.text],
   ["Rollout-trained", last["K10 long, rollout"], HEX.orange], ["Teacher-forced", last["K10 long, teacher-forced"], HEX.blue]]
    .forEach(([label, v, col]) => {
      const lx = ch.x + ch.w * (pl.x + pl.w) + 0.05, ly = yAt(v);
      s.addShape(pres.shapes.LINE, { x: lx, y: ly, w: 0.18, h: 0, line: { color: col, width: 2.5 }, objectName: label + " key" });
      text(s, label, { x: lx + 0.22, y: ly - 0.13, w: 1.2, h: 0.26, fontSize: 11, bold: label === "Rollout-trained", objectName: label + " end label" });
    });

  const callouts = [
    [`${allLong["skill (cap 30)"]} of 30 steps`, `beat persistence on all 5 seeds (95% interval ${allLong["skill lo"]} to ${allLong["skill hi"]}). One-step twin: ${allE0["skill (cap 30)"]} steps (${allE0["skill lo"]} to ${allE0["skill hi"]}).`],
    [`${allLong["E(30)"].toFixed(3)}`, `error at 5 min (interval ${allLong["E(30) lo"].toFixed(3)} to ${allLong["E(30) hi"].toFixed(3)}) vs ${allLong["persistence E(30)"].toFixed(3)} for persistence and ${allE0["E(30)"].toFixed(2)} one-step.`],
    [`×${ratio5.toFixed(1)}`, `cost of feeding back its own predictions at 5 min (rollout ÷ teacher-forced). One-step twin: ×${Math.round(ratioE0)}.`],
  ];
  callouts.forEach(([big, small], i) => {
    const y = 1.8 + i * 1.55;
    card(s, 9.5, y, 3.28, 1.4, "Callout card " + (i + 1));
    text(s, big, { x: 9.7, y: y + 0.1, w: 2.9, h: 0.55, fontSize: 28, bold: true, color: C.accent1, objectName: "Callout " + (i + 1) });
    text(s, small, { x: 9.7, y: y + 0.66, w: 2.9, h: 0.68, fontSize: 12, valign: "top", objectName: "Callout text " + (i + 1) });
  });
  text(s, [{ text: "Fixed: ", options: { bold: true } }, { text: "split, network (LSTM, 128 units, last 10 states), optimizer, evaluation.   " },
    { text: "Changed: ", options: { bold: true } }, { text: "loss on 1 step vs. on 10 steps of its own predictions." }],
    { x: 2.35, y: 6.5, w: 10.43, h: 0.35, fontSize: 13, color: C.text2, objectName: "Fixed and changed" });
  s.addNotes(NOTES[1].join("\n"));

  // ================= 2. Error analysis =================
  s = pres.addSlide({ masterName: "ISU_CONTENT" });
  s.addText("ANALYSIS  ·  SUCCESSES AND FAILURES", { placeholder: "label" });
  s.addText("Slow Faults Lose Only the First Seconds", { placeholder: "title" });
  text(s, "Skill horizon = steps in a row from the start that beat persistence. Overtake step = first step after which the twin wins at every later step.",
    { x: 2.35, y: 1.38, w: 10.43, h: 0.3, fontSize: 13, italic: true, color: C.text2, objectName: "Definitions" });

  const hdr = ["Fault type", "One-step twin\nskill (5 seeds)", "Rollout-trained\nskill (5 seeds)", "Rollout-trained\novertake step"]
    .map((t) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.orange }, align: "center", valign: "middle" } }));
  const rows = TYPES.map((t) => typeRow(t).map((v, j) => ({ text: v, options: {
    align: j === 0 ? "left" : "center", bold: j === 0,
    fill: { color: ["SGATR", "SGBTR", "LLB"].includes(t) ? "FDE8D7" : HEX.white } } })));
  s.addTable([hdr, ...rows], { x: 2.35, y: 1.8, w: 6.9, colW: [1.35, 1.65, 1.75, 2.15], rowH: 0.36,
    fontSize: 12, fontFace: "Calibri", color: HEX.text, border: { type: "solid", pt: 0.75, color: HEX.border }, margin: 0.04,
    objectName: "Per type table" });
  text(s, "Shaded: slow faults. * LLB, 3 seeds: win from step 3 or 4, then fall behind again after about 8 min (separate check on the saved models).",
    { x: 2.35, y: 6.0, w: 6.9, h: 0.4, fontSize: 11, italic: true, color: C.text2, valign: "top", objectName: "Table note" });

  const facts = [
    ["Slow faults", "Persistence is almost exact over 10 s. The twin loses step 1, then has about half of persistence's error by 5 min."],
    [`${pct(sLong.caught, sLong.real)} of trips`, `predicted, ${pct(sLong.within1, sLong.real)} within 10 s. Invented trips: ${pct(sLong.falseTrips, sLong.noTrip)} of runs (one-step twin ${pct(sE0.falseTrips, sE0.noTrip)}).`],
    ["Normal operation", `Unsolved: within tolerance 0.2 for ${Math.min(...longH)} to ${Math.max(...longH)} steps; persistence ${persH} (30 min). Worse than persistence at every step.`],
  ];
  facts.forEach(([big, small], i) => {
    const y = 1.8 + i * 1.55;
    card(s, 9.5, y, 3.28, 1.4, "Fact card " + (i + 1));
    text(s, big, { x: 9.7, y: y + 0.1, w: 2.9, h: 0.5, fontSize: 22, bold: true, color: C.accent1, objectName: "Fact " + (i + 1) });
    text(s, small, { x: 9.7, y: y + 0.6, w: 2.9, h: 0.75, fontSize: 12, valign: "top", objectName: "Fact text " + (i + 1) });
  });
  s.addNotes(NOTES[2].join("\n"));

  // ================= 3. Limits, plan, question =================
  s = pres.addSlide({ masterName: "ISU_CONTENT" });
  s.addText("LIMITS  ·  PLAN  ·  QUESTION", { placeholder: "label" });
  s.addText("What Is Not Yet Established", { placeholder: "title" });
  const colsSpec = [
    ["Not yet established", [
      "Unseen severities: train and test share neighboring severities",
      "Ranking the two rollout-trained twins: both hit the 5- and 10-min caps",
      "Normal operation: only 4 ramps; no model beats persistence",
      "One simulated plant; no claim for real plants"]],
    ["Next, in priority order", [
      "Held-out severity split (largest threat)",
      "Normal operation: ramps in training, more seeds",
      "Rollouts to 30 min; K = 20; log scaling",
      "Input window W = 1, 5, 10, 30"]],
  ];
  colsSpec.forEach(([head, items], i) => {
    const x = 2.35 + i * 5.36, y = 1.6, w = 5.07, h = 3.0;
    card(s, x, y, w, h, head + " card");
    text(s, head, { x: x + 0.3, y: y + 0.2, w: w - 0.6, h: 0.45, fontSize: 18, bold: true, color: C.accent1, objectName: head + " head" });
    text(s, items.map((t, j) => ({ text: t, options: i === 1 ? { bullet: { type: "number" }, breakLine: j < items.length - 1 }
      : { bullet: true, breakLine: j < items.length - 1 } })),
      { x: x + 0.3, y: y + 0.75, w: w - 0.6, h: h - 0.95, fontSize: 15, valign: "top", paraSpaceAfter: 6, objectName: head + " items" });
  });
  card(s, 2.35, 4.85, 10.43, 1.55, "Question card", HEX.orange);
  text(s, [
    { text: "Feedback question  ", options: { bold: true, fontSize: 13, charSpacing: 2, breakLine: true } },
    { text: "Should the final paper claim faults only and report normal operation as a measured negative result, or should the remaining weeks go to a normal-operation twin, even if it delays the held-out severity test?", options: { fontSize: 18, bold: true } },
  ], { x: 2.65, y: 4.95, w: 9.85, h: 1.35, color: HEX.white, objectName: "Question text" });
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
