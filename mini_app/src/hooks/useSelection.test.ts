import { describe, expect, it } from 'vitest';
import { between } from './useSelection';

describe('between', () => {
  const order = ['a', 'b', 'c', 'd'];

  it('takes both ends, in either direction', () => {
    expect(between(order, 'b', 'd')).toEqual(['b', 'c', 'd']);
    expect(between(order, 'd', 'b')).toEqual(['b', 'c', 'd']);
  });

  it('is only the item when nothing was chosen before, or it is gone', () => {
    expect(between(order, null, 'c')).toEqual(['c']);
    expect(between(order, 'x', 'c')).toEqual(['c']);
  });
});
