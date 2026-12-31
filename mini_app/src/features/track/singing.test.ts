import { describe, expect, it } from 'vitest';
import type { TrackLyricsText } from '../../api/types';
import { lineAt, linesOnly, wordsBegun } from './singing';

describe('what is sung at a moment', () => {
  it('finds the line', () => {
    const lines = [1000, 3000, 3000, 9000].map((time_ms) => ({ time_ms }));
    expect([0, 1000, 2999, 3000, 8999, 99_999].map((at) => lineAt(lines, at))).toEqual([
      -1, 0, 0, 2, 2, 3,
    ]);
    expect(lineAt([], 5)).toBe(-1);
  });

  it('counts the words that have begun', () => {
    const words = [100, 200, 300].map((ms) => ({ start_ms: ms, end_ms: ms, text: 'a' }));
    expect([0, 100, 250, 900].map((at) => wordsBegun(words, at))).toEqual([0, 1, 2, 3]);
  });

  it('makes do with the times of lines', () => {
    const lyrics = {
      lines: [
        { time_ms: 5, text: 'a', translation: 'b', index: 0 },
        { time_ms: null, text: 'c', translation: null, index: 1 },
      ],
    } as TrackLyricsText;
    expect(linesOnly(lyrics)).toEqual([{ time_ms: 5, text: 'a', words: [], second: 'b' }]);
  });
});
