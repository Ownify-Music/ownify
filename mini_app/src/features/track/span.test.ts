import { describe, expect, it } from 'vitest';
import { cutsSomething, firstSpan, keyTarget, moveEdge, wavePath } from './span';

describe('the part that stays', () => {
  const span = { start: 1000, end: 20_000 };

  it('keeps five seconds and stays inside the track', () => {
    expect(moveEdge(span, 'start', 19_000, 30_000)).toEqual({ start: 15_000, end: 20_000 });
    expect(moveEdge(span, 'start', -5, 30_000).start).toBe(0);
    expect(moveEdge(span, 'end', 1200, 30_000).end).toBe(6000);
    expect(moveEdge(span, 'end', 99_000, 30_000).end).toBe(30_000);
    expect(moveEdge(span, 'end', 7000.4, 30_000).end).toBe(7000);
  });

  it('begins without the long silence', () => {
    expect(firstSpan(200_000, 6000, 12_000)).toEqual({ start: 5500, end: 189_000 });
    expect(firstSpan(200_000, null, null)).toEqual({ start: 0, end: 200_000 });
    expect(firstSpan(20_000, 20_000, 20_000)).toEqual({ start: 0, end: 20_000 });
  });

  it('knows whether anything goes', () => {
    expect(cutsSomething({ start: 0, end: 30_000 }, 30_000)).toBe(false);
    expect(cutsSomething(span, 30_000)).toBe(true);
    expect(cutsSomething({ start: 0, end: 4000 }, 4500)).toBe(false);
  });

  it('moves by keys', () => {
    expect(keyTarget('ArrowRight', false, 1000, 9000)).toBe(1100);
    expect(keyTarget('ArrowLeft', true, 1000, 9000)).toBe(0);
    expect(keyTarget('PageUp', false, 1000, 9000)).toBe(6000);
    expect(keyTarget('End', false, 1000, 9000)).toBe(9000);
    expect(keyTarget('Tab', false, 1000, 9000)).toBeNull();
  });

  it('is drawn', () => {
    expect(wavePath([0, 100])).toBe('M0 50L0 49.2H1L1 0.0H2L2 100.0H1L1 50.8H0Z');
  });
});
