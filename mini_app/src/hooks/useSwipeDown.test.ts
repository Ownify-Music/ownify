import { describe, expect, it } from 'vitest';
import { closesSheet, lastSpeed } from './useSwipeDown';

describe('a sheet under the finger', () => {
  it('closes past a third of its height, however slowly', () => {
    expect(closesSheet(201, 600, 0)).toBe(true);
    expect(closesSheet(199, 600, 0.1)).toBe(false);
  });

  it('closes with a quick movement, not with a twitch', () => {
    expect(closesSheet(60, 600, 1)).toBe(true);
    expect(closesSheet(10, 600, 3)).toBe(false);
    // pulled down and quickly put back
    expect(closesSheet(60, 600, -1)).toBe(false);
  });

  it('counts the speed of the end only', () => {
    const quickThenStill = [
      { y: 0, at: 0 },
      { y: 100, at: 50 },
      { y: 100, at: 300 },
    ];
    expect(lastSpeed(quickThenStill, 320)).toBe(0);
    expect(lastSpeed([{ y: 0, at: 0 }, { y: 80, at: 80 }], 80)).toBe(1);
    expect(lastSpeed([], 10)).toBe(0);
  });
});
