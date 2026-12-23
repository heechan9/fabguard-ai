import assert from 'node:assert/strict';
import test from 'node:test';
import {compareFeedback, rankFeedback} from '../../web/research-hub/feedback.mjs';

const failedIds = new Set(['A2', 'A3', 'B1', 'B2', 'C3']);
const cases = [
  [2, 36, [6, 5, 4], ['A2 A3', 'A1 A2', 'A1 A3'], [2, 1, 1]],
  [7, 24, [2, 5, 4], ['B1 B3', 'B1 B2', 'B2 B3'], [1, 2, 1]],
  [14, 12, [1, 1, 3], ['C2 C1', 'C1 C2', 'C3 C1'], [0, 0, 1]],
];

for (const [delay, available, counts, orders, hits] of cases) {
  for (const [i, mode] of ['signal', 'zero', 'weight'].entries()) {
    test(`fixed budget and post-selection accounting for ${delay} days / ${mode}`, () => {
      const ranked = rankFeedback(delay, mode);
      assert.equal(ranked.available, available);
      assert.deepEqual(ranked.groups.map(row => row.count), counts);
      assert.ok(ranked.groups.every(row => row.total * 3 === available));
      assert.equal(ranked.selected.length, 2);
      assert.ok(ranked.selected.every(row => !('failed' in row)));
      assert.equal(ranked.selected.map(row => row.id).join(' '), orders[i]);
      const report = compareFeedback(delay, mode);
      assert.equal(report.hits, hits[i]);
      assert.equal(report.failures, 5);
      assert.equal(report.hits - 2, report.gained.length - report.lost.length);
      assert.deepEqual(report.reference, ['A2', 'A3']);
      const ids = orders[i].split(' ');
      assert.deepEqual(report.selected.map(row => [row.id, row.failed]),
        ids.map(id => [id, failedIds.has(id)]));
      const found = ids.filter(id => failedIds.has(id));
      assert.deepEqual(report.gained, found.filter(id => !['A2', 'A3'].includes(id)));
      assert.deepEqual(report.lost, ['A2', 'A3'].filter(id => !found.includes(id)));
    });
  }
}

test('same hit count need not mean the same items were found', () => {
  const change = compareFeedback(7, 'zero');
  assert.deepEqual(change.gained, ['B1', 'B2']);
  assert.deepEqual(change.lost, ['A2', 'A3']);
});

test('modes cannot mutate the fixture or silently fall back', () => {
  const result = compareFeedback(2, 'signal');
  result.selected[0].id = 'B3';
  assert.equal(compareFeedback(2, 'signal').selected[0].id, 'A2');
  for (const bad of [0, '2', 3, NaN, Infinity, null]) {
    assert.throws(() => compareFeedback(bad, 'signal'), RangeError);
  }
  assert.throws(() => compareFeedback(2, 'other'), RangeError);
});
