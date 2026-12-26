// Self-contained synthetic example. No external data or production dependencies.
// Run: node tests/synthetic_specimen_split.mjs
// Identity keys must come from a trusted manifest; filenames are not identity.
function requireDisjointSpecimens(rows, manifest) {
  const splits = new Set(["train", "validation", "test"]);
  const ownerBySpecimen = new Map();
  const seenRows = new Set();
  for (const { rowId, split } of rows) {
    if (!splits.has(split)) throw new Error("invalid split");
    if (seenRows.has(rowId)) throw new Error("duplicate row ID");
    seenRows.add(rowId);
    const specimen = manifest.get(rowId);
    if (typeof specimen !== "string" || !/^toy-[A-Z]+$/.test(specimen)) {
      throw new Error("no trusted specimen key");
    }
    if (ownerBySpecimen.has(specimen) && ownerBySpecimen.get(specimen) !== split) {
      throw new Error("specimen spans splits");
    }
    ownerBySpecimen.set(specimen, split);
  }
  return ownerBySpecimen.size;
}

const manifest = new Map([
  ["toy-channel-one", "toy-A"],
  ["toy-channel-two", "toy-A"],
  ["toy-augmentation", "toy-A"],
  ["toy-unrelated", "toy-B"],
  ["toy-third", "toy-C"],
  ["toy-invalid", " toy-A"],
]);
const row = (rowId, split) => ({ rowId, split });
const cases = [
  ["disjoint", [row("toy-channel-one", "train"), row("toy-augmentation", "train"), row("toy-unrelated", "validation"), row("toy-third", "test")], 3],
  ["cross-channel", [row("toy-channel-one", "train"), row("toy-channel-two", "test")], "specimen spans splits"],
  ["cross-augmentation", [row("toy-augmentation", "validation"), row("toy-channel-one", "test")], "specimen spans splits"],
  ["unknown", [row("toy-new", "test")], "no trusted specimen key"],
  ["invalid key", [row("toy-invalid", "test")], "no trusted specimen key"],
  ["duplicate", [row("toy-third", "test"), row("toy-third", "test")], "duplicate row ID"],
  ["invalid split", [row("toy-third", "unassigned")], "invalid split"],
];
for (const [name, rows, expected] of cases) {
  let actual;
  try {
    actual = requireDisjointSpecimens(rows, manifest);
  } catch (error) {
    actual = error.message;
  }
  if (actual !== expected) throw new Error(name + ": expected " + expected + ", got " + actual);
}
console.log(cases.length + "/" + cases.length + " synthetic cases passed");
