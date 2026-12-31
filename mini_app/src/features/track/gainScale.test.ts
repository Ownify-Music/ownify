import { describe, expect, it } from 'vitest';
import { GAIN_ZERO, gainBar } from './gainScale';

describe('gainBar', () => {
  it('grows from the zero line to either side', () => {
    expect(gainBar(0)).toEqual({ start: GAIN_ZERO, width: 0 });
    expect(gainBar(-12).start + gainBar(-12).width).toBeCloseTo(GAIN_ZERO);
    expect(gainBar(-12).width).toBeCloseTo(gainBar(12).width);
    expect(gainBar(6).start).toBe(GAIN_ZERO);
  });

  it('stays on the ladder', () => {
    expect(gainBar(-60)).toEqual({ start: 0, width: GAIN_ZERO });
    expect(gainBar(40).start + gainBar(40).width).toBeCloseTo(100);
  });
});
