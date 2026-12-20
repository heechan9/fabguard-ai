// Standalone synthetic contract for code review only. Run: node docs/examples/synthetic-metrology-review.cjs
// Values and IDs are invented. This does not load files, change a deployed pipeline, or estimate field performance.
const equal = (a, b) => JSON.stringify(a) === JSON.stringify(b);
function expect(name, value, expected) {
  if (!equal(value, expected)) throw new Error(name + ": unexpected result");
}
function centerThree(values) {
  if (!Array.isArray(values) || values.length !== 3 ||
      ![0, 1, 2].every((i) => Number.isFinite(values[i]))) throw new Error("Expected three finite points");
  const median = [...values].sort((a, b) => a - b)[1];
  return values.map((value) => value - median);
}

// Minimum shape check only: PASS does not establish calibration, linearity, or a valid physical measurement.
// minSpan and minSide are toy thresholds, not instrument settings. Use a declared direction for unipolar sweeps.
function checkSweep(v, current, mode) {
  if (!["bipolar", "positive", "negative"].includes(mode)) return "REVIEW_PROTOCOL";
  if (!Array.isArray(v) || !Array.isArray(current) || v.length !== current.length || v.length < 3)
    return "REVIEW_INPUT";
  let low = Infinity, high = -Infinity;
  for (let i = 0; i < v.length; i++) {
    if (!Number.isFinite(v[i]) || !Number.isFinite(current[i])) return "REVIEW_INPUT";
    low = Math.min(low, v[i]);
    high = Math.max(high, v[i]);
  }
  if (!Number.isFinite(high - low) || high - low < 1) return "REVIEW_SPAN";
  if (mode === "bipolar" && !(low <= -0.5 && high >= 0.5)) return "REVIEW_POLARITY";
  if ((mode === "positive" && low < 0) || (mode === "negative" && high > 0))
    return "REVIEW_POLARITY";
  return "SHAPE_OK";
}

// Same identifiers are useful to screen pairs, but never sufficient for a causal claim.
function comparisonTier(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || !a.trim() || !b.trim()) return "DESCRIPTIVE";
  return a === b ? "MATCHED_SETTING_ONLY" : "DESCRIPTIVE";
}

const baseline = [1, 2, 3];
const contactShift = [6, 7, 8];
const defectShift = [6, 7, 8];
expect("uniform defect amplitude is lost", centerThree(defectShift), centerThree(baseline));
expect("nuisance also lost", centerThree(contactShift), centerThree(baseline));
expect("shape change can survive", centerThree([1, 2, 8]), [-1, 0, 6]);

const cases = [
  [[1, 1, 1], [1, 2, 3], "bipolar", "REVIEW_SPAN"],
  [[0, 1, 2], [0, 2, 4], "bipolar", "REVIEW_POLARITY"],
  [[-1, 0, 1], [-2, NaN, 2], "bipolar", "REVIEW_INPUT"],
  [[-1, 0, Infinity], [-2, 0, 2], "bipolar", "REVIEW_INPUT"],
  [[-1, , 1], [-2, 0, 2], "bipolar", "REVIEW_INPUT"],
  [[-1, 0, 1], [-2, 0, 2], "bipolar", "SHAPE_OK"],
  [[0, 1, 2], [0, 2, 4], "positive", "SHAPE_OK"],
  [[-2, -1, 0], [-4, -2, 0], "negative", "SHAPE_OK"],
  [[0, 1, 2], [0, 2, 4], "", "REVIEW_PROTOCOL"]
];
cases.forEach(([v, current, mode, expected], i) => expect("toy sweep " + i, checkSweep(v, current, mode), expected));
expect("unknown setting", comparisonTier("setup-A", ""), "DESCRIPTIVE");
expect("different settings", comparisonTier("setup-A", "setup-B"), "DESCRIPTIVE");
expect("matching settings only", comparisonTier("setup-A", "setup-A"), "MATCHED_SETTING_ONLY");
