/** The part of a track that stays, in milliseconds. */
export interface Span {
  start: number;
  end: number;
}

export type Edge = keyof Span;

/** What stays at least; the server refuses less. */
export const SHORTEST_MS = 5000;
/** One press of an arrow key or a button. */
export const STEP_MS = 100;
// as the server leaves them when it cuts silence off
const KEPT_AT_START_MS = 500;
const KEPT_AT_END_MS = 1000;

/** Moves one end; the other one and the ends of the track hold it. */
export function moveEdge(span: Span, edge: Edge, to: number, duration: number): Span {
  const at = Math.round(to);
  return edge === 'start'
    ? { ...span, start: Math.max(0, Math.min(at, span.end - SHORTEST_MS)) }
    : { ...span, end: Math.min(duration, Math.max(at, span.start + SHORTEST_MS)) };
}

/** Where the handles stand first: without the long silence, if there is any. */
export function firstSpan(
  duration: number,
  leading: number | null,
  trailing: number | null,
): Span {
  const span = {
    start: Math.max(0, (leading ?? 0) - KEPT_AT_START_MS),
    end: Math.min(duration, duration - (trailing ?? 0) + KEPT_AT_END_MS),
  };
  return span.end - span.start < SHORTEST_MS ? { start: 0, end: duration } : span;
}

/** Whether there is anything to cut off. */
export function cutsSomething(span: Span, duration: number): boolean {
  return duration - (span.end - span.start) >= STEP_MS && duration > SHORTEST_MS;
}

const LARGE_STEP_MS = 5000;

/** Where a key moves a handle to; `null`: the key does not. */
export function keyTarget(
  key: string,
  shift: boolean,
  at: number,
  duration: number,
): number | null {
  const step = shift ? STEP_MS * 10 : STEP_MS;
  switch (key) {
    case 'ArrowRight':
    case 'ArrowUp':
      return at + step;
    case 'ArrowLeft':
    case 'ArrowDown':
      return at - step;
    case 'PageUp':
      return at + LARGE_STEP_MS;
    case 'PageDown':
      return at - LARGE_STEP_MS;
    case 'Home':
      return 0;
    case 'End':
      return duration;
    default:
      return null;
  }
}

/** The outline of the peaks around a middle line, for a viewBox `peaks × 100`. */
export function wavePath(peaks: number[]): string {
  // silence is a thin line, not nothing
  const half = peaks.map((peak) => Math.max(0.8, Math.min(100, peak) / 2));
  const top = half.map((h, x) => `L${x} ${(50 - h).toFixed(1)}H${x + 1}`);
  const bottom = half.map((h, x) => `L${x + 1} ${(50 + h).toFixed(1)}H${x}`).reverse();
  return `M0 50${top.join('')}${bottom.join('')}Z`;
}
