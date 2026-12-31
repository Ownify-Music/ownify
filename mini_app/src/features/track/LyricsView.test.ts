import { describe, expect, it } from 'vitest';
import { FIRST_LINES, foldedCount } from './LyricsView';
import { draftPosition } from './useLineEditing';

describe('foldedCount', () => {
  it('folds only a text that is clearly longer', () => {
    expect(foldedCount(0)).toBe(0);
    expect(foldedCount(FIRST_LINES + 1)).toBe(FIRST_LINES + 1);
    expect(foldedCount(60)).toBe(FIRST_LINES);
  });
});

describe('draftPosition', () => {
  const line = (index: number, time_ms: number) => ({
    index,
    time_ms,
    text: 'La',
    translation: null,
  });
  const draft = {
    index: 3,
    time_ms: 9000,
    text: '',
    translation: '',
    version: 'v',
    conflict: false,
  };

  it('is the very line of one sung twice', () => {
    expect(draftPosition([line(3, 1000), line(4, 5000), line(3, 9000)], draft)).toBe(2);
  });

  it('is any with its number when the times have moved, or none', () => {
    expect(draftPosition([line(2, 1000), line(3, 5000)], draft)).toBe(1);
    expect(draftPosition([line(2, 1000)], draft)).toBe(-1);
  });
});
