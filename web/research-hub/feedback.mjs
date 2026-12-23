// Synthetic only. One row per production date, four earlier items per tool.
const toolIds = ['A', 'B', 'C'];
const history = [
  { age: 17, A: 1, B: 1, C: 3 },
  { age: 10, A: 1, B: 4, C: 1 },
  { age: 4,  A: 4, B: 0, C: 0 },
];

// Current outcomes live outside the ranking inputs. Higher points get priority.
const candidates = [
  ['A1', 56, 94], ['A2', 92, 38], ['A3', 74, 76],
  ['B1', 89, 53], ['B2', 42, 87], ['B3', 71, 68],
  ['C1', 75, 79], ['C2', 86, 50], ['C3', 33, 91],
];
const failed = new Set(['A2', 'A3', 'B1', 'B2', 'C3']);

export function rankFeedback(delay, mode) {
  if (![2, 7, 14].includes(delay) || !['signal', 'zero', 'weight'].includes(mode)) {
    throw new RangeError('Unknown feedback scenario');
  }
  const available = history.filter(row => row.age > delay);
  const total = available.length * 4;
  const groups = toolIds.map(tool => ({
    tool, total, count: available.reduce((sum, row) => sum + row[tool], 0),
  }));
  const counts = new Map(groups.map(g => [g.tool, g.count]));
  const ordered = candidates.map(([id, signal, weight]) => ({
    id, tool: id[0], points: mode === 'signal' ? signal : mode === 'weight' ? weight : 0,
  }));
  // All tools have equal denominators. The count order is the rate order.
  ordered.sort((a, b) => counts.get(b.tool) - counts.get(a.tool) ||
    b.points - a.points || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  return { groups, selected: ordered.slice(0, 2), available: total * groups.length };
}

export function compareFeedback(delay, mode) {
  const current = rankFeedback(delay, mode);
  const reference = rankFeedback(2, 'signal').selected.map(row => row.id);
  const ids = current.selected.map(row => row.id);
  const gained = ids.filter(id => failed.has(id) && !reference.includes(id));
  const lost = reference.filter(id => failed.has(id) && !ids.includes(id));
  const selected = current.selected.map(row => ({...row, failed: failed.has(row.id)}));
  return {
    ...current, selected, reference, gained, lost, failures: failed.size,
    hits: selected.filter(item => item.failed).length,
  };
}
