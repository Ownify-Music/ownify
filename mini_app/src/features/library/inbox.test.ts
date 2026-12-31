import { expect, test } from 'vitest';
import { validDecisions } from './inbox';

test('only decisions about files that wait for one are sent', () => {
  const left = [
    { path: 'a', outcome: 'conflict', existing: 'x' },
    { path: 'b', outcome: 'conflict', existing: 'x' },
    { path: 'c', outcome: 'unknown', existing: null },
  ];
  expect(
    validDecisions({ a: 'replace', b: 'skip', c: 'replace', gone: 'keep_both' }, left),
  ).toEqual({ a: 'replace' });
});
