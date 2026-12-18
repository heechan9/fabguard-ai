// Hand-built, three-class vote examples. Positive means the left side wins
// in [normal vs A, normal vs B, A vs B]. There is no fitting or random draw.
export const inputs = [
  ['01',  0.24,  0.31,  4.00],
  ['02', -0.30,  3.20,  0.33],
  ['03',  0.26, -0.02, -1.70],
  ['04', -0.06,  0.16,  1.35],
  ['05',  1.80,  0.75, -0.60],
  ['06', -1.20, -0.72, -1.52],
  ['07',  0.47,  0.52,  0.20],
  ['08', -0.90,  0.83,  0.80],
];
export const labels = {
  first: ['A', 'A', 'A', 'B', '정상', 'B', '정상', 'A'],
  second: ['A', 'B', 'B', 'A', '정상', 'B', 'B', 'A'],
};

function classify([id, x, y, z]) {
  const pairs = [[x, y], [-x, z], [-y, -z]];
  const votes = pairs.map(([a, b]) => Number(a > 0) + Number(b > 0));
  // This teaching set excludes tied votes and zero margins.
  if (![x,y,z].every(v => Number.isFinite(v) && v !== 0) || !votes.includes(2)) {
    throw new RangeError('Expected a unique pairwise winner');
  }
  const winner = votes.indexOf(2);
  const scores = pairs.map(([a,b], i) => {
    const sum = a + b;
    if (!Number.isFinite(sum)) throw new RangeError('Invalid sum');
    return votes[i] + sum / (3 * (1 + Math.abs(sum)));
  }).sort((a,b) => b - a);
  return {id, prediction: ['정상','A','B'][winner], gap: scores[0] - scores[1],
    margin: Math.min(...pairs[winner])};
}

export function select(rows, budget) {
  if (!Number.isInteger(budget) || budget < 1 || budget > rows.length ||
      rows.some(([id]) => typeof id !== 'string' || !id) ||
      new Set(rows.map(([id]) => id)).size !== rows.length) {
    throw new RangeError('Invalid budget or IDs');
  }
  const cases = rows.map(classify);
  const rank = key => [...cases].sort((a,b) =>
    a[key] - b[key] || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  const gap = rank('gap').slice(0, budget);
  const ordered = rank('margin');
  const keep = gap.filter(row => row.prediction === '정상');
  const guarded = [...keep, ...ordered.filter(row => !keep.includes(row))].slice(0, budget);
  return {cases, queues: [gap, ordered.slice(0, budget), guarded]};
}

export function compare(budget, scenario) {
  const {cases, queues} = select(inputs, budget);
  if (!Object.hasOwn(labels, scenario)) throw new RangeError('Unknown example');
  // Reference labels are joined only after all queues are fixed.
  const rows = cases.map((row,i) => ({...row, truth: labels[scenario][i]}));
  const errors = rows.filter(row => row.prediction !== row.truth);
  const results = queues.map(queue => {
    const ids = queue.map(row => row.id);
    const missed = errors.filter(row => !ids.includes(row.id));
    return {ids, caught: errors.length - missed.length, missed: missed.length,
      falseNormal: missed.filter(row => row.prediction === '정상').length};
  });
  return {rows, results, wrong: errors.length};
}
