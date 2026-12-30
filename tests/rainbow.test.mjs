import { test } from 'node:test';
import assert from 'node:assert/strict';
import { compare, gameLink, parseGame } from '../web/rainbow-model.mjs';

const pair = [
  { slug: 'd1', events: [[2017, 0, 10], [2019, 1, 7]] },
  { slug: 'd2', events: [[2017, 1, 3]] }
];
const round = { key: 'pair', lakes: pair };

test('compares fish counts across repeated releases and handles either lead or a tie', () => {
  assert.deepEqual(compare(pair), { totals: [10, 10], winner: 2, margin: 0, records: 3 });
  assert.equal(compare([pair[0]]).winner, 0);
  assert.equal(compare([pair[1]]).winner, 1);
});

test('answer links keep a lake selection and play links start with all lakes', () => {
  assert.equal(gameLink(round), '#rainbow=pair&view=play');
  assert.equal(gameLink(round, pair), '#rainbow=pair&view=answer');
  assert.deepEqual(parseGame(gameLink(round, [pair[1]]), [round]), {
    round, answer: true, selected: [pair[1]]
  });
  assert.equal(parseGame(gameLink(round), [round]).answer, false);
});

test('other routes stay untouched and invalid or duplicated lake IDs restore every lake', () => {
  assert.equal(parseGame('#rainbow=bogus&view=answer', [round]), null);
  assert.equal(parseGame('#dive', [round]), null);
  for (const lakes of ['d1.d1','bogus','d1.bogus','']) {
    assert.deepEqual(parseGame('#rainbow=pair&view=answer&lakes=' + lakes, [round]).selected, pair);
  }
});
