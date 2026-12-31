/** Where a ReplayGain value stands on the ladder, in per cent of its width. */

export const GAIN_MIN = -24;
export const GAIN_MAX = 12;

const place = (gain: number) =>
  ((Math.min(GAIN_MAX, Math.max(GAIN_MIN, gain)) - GAIN_MIN) / (GAIN_MAX - GAIN_MIN)) *
  100;

/** The zero line. */
export const GAIN_ZERO = place(0);

/** The bar between the zero line and the value. */
export function gainBar(gain: number): { start: number; width: number } {
  const end = place(gain);
  return { start: Math.min(end, GAIN_ZERO), width: Math.abs(end - GAIN_ZERO) };
}
