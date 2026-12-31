import { describe, expect, it } from 'vitest';
import { parseQuietHours, withHour } from './quietHours';

describe('quiet hours', () => {
  it('reads what the backend writes', () => {
    expect(parseQuietHours('23-08')).toEqual({ from: 23, to: 8 });
    expect(parseQuietHours('off')).toBeNull();
  });

  it('changes one end', () => {
    expect(withHour({ from: 23, to: 8 }, 'to', 7)).toBe('23-07');
    expect(withHour({ from: 23, to: 8 }, 'from', 0)).toBe('00-08');
  });

  it('never starts and ends at the same hour', () => {
    expect(withHour({ from: 22, to: 23 }, 'from', 23)).toBe('23-00');
    expect(withHour({ from: 0, to: 8 }, 'to', 0)).toBe('23-00');
  });
});
