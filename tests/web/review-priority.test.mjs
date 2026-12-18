import test from 'node:test';
import assert from 'node:assert/strict';
import {compare, inputs, select} from '../../web/research-hub/review.mjs';

test('the same budget can capture more errors while missing a false normal', () => {
  const a = compare(2, 'first');
  assert.equal(a.wrong, 3);
  assert.deepEqual(a.results, [
    {ids:['01','02'], caught:1, missed:2, falseNormal:0},
    {ids:['03','04'], caught:2, missed:1, falseNormal:1},
    {ids:['01','03'], caught:2, missed:1, falseNormal:0},
  ]);
  assert.deepEqual(compare(2, 'second').results.map(q => q.caught), [2,0,1]);
});

test('labels never change queues and each existing normal review is retained', () => {
  for (let k = 1; k <= inputs.length; k++) {
    const a = compare(k, 'first');
    const b = compare(k, 'second');
    assert.deepEqual(a.results.map(q => q.ids), b.results.map(q => q.ids));
    for (const {rows, results, wrong} of [a,b]) {
      const [base,,guarded] = results;
      for (const row of rows) {
        if (row.prediction === '정상' && base.ids.includes(row.id)) {
          assert.ok(guarded.ids.includes(row.id));
        }
      }
      for (const q of results) {
        assert.equal(q.ids.length, k);
        assert.equal(new Set(q.ids).size, k);
        assert.equal(q.caught + q.missed, wrong);
        assert.ok(q.falseNormal <= q.missed);
      }
      assert.ok(guarded.falseNormal <= base.falseNormal);
    }
  }
});

test('signed pairwise scores use the winner perspective and ties use ID', () => {
  const {cases, queues} = select([['02',-1,1,2],['01',-1,1,2]], 1);
  assert.equal(cases[0].prediction, 'A');
  assert.equal(cases[0].gap, 1.25);
  assert.equal(cases[0].margin, 1);
  assert.ok(queues.every(q => q[0].id === '01'));
});

test('invalid budgets, ambiguous votes, missing scores and duplicate IDs fail closed', () => {
  for (const k of [0, 1.5, NaN, inputs.length + 1]) assert.throws(() => select(inputs,k), RangeError);
  for (const value of [0, NaN, Infinity, undefined]) {
    assert.throws(() => select([['01',value,1,1]],1), RangeError);
  }
  assert.throws(() => select([['01',1,-1,1]],1), RangeError);
  assert.throws(() => select([inputs[0],inputs[0]],1), RangeError);
  assert.throws(() => compare(1, 'other'), RangeError);
});
