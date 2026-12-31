import { describe, expect, it } from 'vitest';
import { createFormat } from './format';

const NOW = Date.parse('2026-01-10T12:00:00Z');

describe('formatting', () => {
  it('writes sizes in the units of the language', () => {
    expect(createFormat('en').size(1536)).toBe('1.5 kB');
    expect(createFormat('ru').size(300 * 1024 * 1024)).toBe('300 МБ');
    expect(createFormat('en').size(12)).toBe('12 byte');
  });

  it('writes amounts below a cent with their first digits', () => {
    const { money } = createFormat('en');
    expect([0, 0.00412, 0.01, 12.5, 1234].map(money)).toEqual([
      '$0.00',
      '$0.0041',
      '$0.01',
      '$12.50',
      '$1,234.00',
    ]);
    expect(createFormat('de').money(1.5)).toBe('1,50\u00a0$');
  });

  it('writes durations alike everywhere', () => {
    expect(createFormat('ar').duration(187_000)).toBe('3:07');
    expect(createFormat('en').duration(3_723_000)).toBe('1:02:03');
  });

  it('says how long ago something was', () => {
    const { relativeTime } = createFormat('en');
    expect(relativeTime('2026-01-10T11:59:50Z', NOW)).toBe('now');
    expect(relativeTime('2026-01-10T11:01:00Z', NOW)).toBe('59 minutes ago');
    expect(relativeTime('2026-01-09T10:00:00Z', NOW)).toBe('yesterday');
    expect(relativeTime('nonsense', NOW)).toBe('');
    expect(createFormat('ru').relativeTime('2026-01-10T09:00:00Z', NOW)).toBe('3 часа назад');
  });

  it('keeps Latin digits in Arabic', () => {
    expect(createFormat('ar').number(1234)).toMatch(/^1.234$/);
  });

  it('names languages', () => {
    expect(createFormat('ru').languageName('ja')).toBe('Японский');
    expect(createFormat('en').languageName('not a tag')).toBe('not a tag');
  });
});

describe('playing time of an album', () => {
  it('leaves out what is zero', () => {
    const { playingTime } = createFormat('en');
    expect(playingTime(42 * 60_000)).toBe('42 min');
    expect(playingTime(72 * 60_000)).toBe('1 hr 12 min');
    expect(playingTime(60 * 60_000)).toBe('1 hr');
    expect(playingTime(null)).toBe('');
  });
});
