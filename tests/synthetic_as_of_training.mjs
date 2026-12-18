// Standalone, synthetic illustration. Run: node tests/synthetic_as_of_training.mjs
// Every timestamp is UTC. A value is eligible only if available BEFORE the cutoff;
// events at the cutoff are held because their ordering is not established.
// Only direct dependencies supplied by a trusted manifest are checked in this example.
// This does not discover missing lineage or guard a production pipeline.
function requireTrainingAvailable(row, cutoff) {
  if (!Number.isSafeInteger(cutoff)) throw new Error("invalid cutoff");
  function check(input, name) {
    if (!Number.isSafeInteger(input?.observedAt) ||
        !Number.isSafeInteger(input?.availableAt)) {
      throw new Error(name + ": missing or invalid timestamp");
    }
    if (input.availableAt < input.observedAt) {
      throw new Error(name + ": invalid time order");
    }
    if (input.availableAt >= cutoff) {
      throw new Error(name + ": not available before cutoff");
    }
  }

  check(row.feature, "feature");
  check(row.label, "label");
  if (row.kind === "direct") return true;
  if (row.kind !== "derived") throw new Error("unknown row kind");
  if (!Array.isArray(row.parents) || row.parents.length === 0) {
    throw new Error("missing parent lineage");
  }
  for (const parent of row.parents) {
    check(parent?.feature, "parent feature");
    check(parent?.label, "parent label");
  }
  return true;
}

const day = (n) => Date.UTC(2035, 0, n);
const at = (observed, available = observed) =>
  ({ observedAt: day(observed), availableAt: day(available) });
const direct = { kind: "direct", feature: at(1, 2), label: at(2, 3) };
const derived = {
  kind: "derived", feature: at(4), label: at(4),
  parents: [direct, { feature: at(2), label: at(3) }],
};
const cutoff = day(5);
const cases = [
  ["old direct row", direct, true],
  ["old derived row", derived, true],
  ["future measurement", { ...direct, feature: at(6) }, "feature: not available before cutoff"],
  ["late-arriving feature", { ...direct, feature: at(1, 6) }, "feature: not available before cutoff"],
  ["delayed label", { ...direct, label: at(2, 6) }, "label: not available before cutoff"],
  ["label at cutoff", { ...direct, label: at(2, 5) }, "label: not available before cutoff"],
  ["backdated derived row with future feature parent",
    { ...derived, parents: [direct, { ...direct, feature: at(6) }] },
    "parent feature: not available before cutoff"],
  ["backdated derived row with future label parent",
    { ...derived, parents: [direct, { ...direct, label: at(2, 6) }] },
    "parent label: not available before cutoff"],
  ["missing lineage", { ...derived, parents: [] }, "missing parent lineage"],
  ["missing label time", { ...direct, label: { observedAt: day(2) } }, "label: missing or invalid timestamp"],
  ["impossible time order", { ...direct, feature: at(3, 2) }, "feature: invalid time order"],
];
for (const [name, row, expected] of cases) {
  let actual;
  try {
    actual = requireTrainingAvailable(row, cutoff);
  } catch (error) {
    actual = error.message;
  }
  if (actual !== expected) throw new Error(name + ": expected " + expected + ", got " + actual);
}
console.log(cases.length + "/" + cases.length + " synthetic cases passed");
