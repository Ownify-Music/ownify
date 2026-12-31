/** What is sung at a moment; knows nothing of the page. */
import type { SungLine, SungWord, TrackLyricsText } from '../../api/types';

/** The line that is sung, or was last; -1 before the first. */
export function lineAt(lines: { time_ms: number }[], at: number): number {
  let low = 0;
  let high = lines.length;
  while (low < high) {
    const middle = (low + high) >> 1;
    if (lines[middle].time_ms <= at) low = middle + 1;
    else high = middle;
  }
  return low - 1;
}

/** How many words of a line have begun. */
export function wordsBegun(words: SungWord[], at: number): number {
  const next = words.findIndex((word) => word.start_ms > at);
  return next === -1 ? words.length : next;
}

/** Lyrics that only know when a line begins; none at all without times. */
export function linesOnly(lyrics: TrackLyricsText): SungLine[] {
  return lyrics.lines.flatMap(({ time_ms, text, translation }) =>
    time_ms === null ? [] : [{ time_ms, text, words: [], second: translation }],
  );
}
