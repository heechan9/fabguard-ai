// Synthetic profile for an offline inspection report. The caller supplies
// native JS arrays and displays each returned row as a depth and two axes.
// The acquisition plan is exactly [0, 500, 1000, 1500, 2000] in this order.
// Each numeric row represents a uniquely observed point. Report the overall
// minimum only when the plan and the whole observation set are valid.
export function profile(depths, records) {
  const plan = [0, 500, 1000, 1500, 2000];
  if (!Array.isArray(records) || !Array.isArray(depths) ||
      depths.length !== plan.length || depths.some((v, i) => v !== plan[i])) {
    return { status: 'withheld', rows: [], minimum: null };
  }

  const points = new Map();
  let invalid = 0;
  for (const r of records) {
    if (!r || !plan.includes(r.depth) || points.has(r.depth) ||
        !Number.isFinite(r.x) || !Number.isFinite(r.y) ||
        r.x <= 0 || r.y <= 0) {
      invalid++;
      continue;
    }
    points.set(r.depth, r);
  }

  const rows = plan.map(depth => ({
    depth, x: points.get(depth)?.x ?? null, y: points.get(depth)?.y ?? null
  }));
  if (invalid || points.size !== plan.length) {
    return { status: 'withheld', rows, minimum: null };
  }
  const minimum = Math.min(...rows.flatMap(row => [row.x, row.y]));
  return { status: 'descriptive_only', rows, minimum };
}
