import type { Format } from '../i18n/format';

/** Measured values as they are written: the sign, the digits, the unit. */
export function soundValues(format: Format) {
  const with_ = (unit: string, digits: number) => (value: number | null) =>
    value === null ? null : `${format.decimal(value, digits)} ${unit}`;
  return {
    loudness: with_('LUFS', 1),
    range: with_('LU', 1),
    gain: with_('dB', 2),
    peak: (value: number | null) => (value === null ? null : format.decimal(value, 3)),
    /** Two numbers of one kind: at the beginning and at the end. */
    both: (first: number | null, second: number | null) =>
      first === null && second === null
        ? null
        : `${format.number(first ?? 0)} / ${format.number(second ?? 0)}`,
  };
}

/** The values that are known, for a `KeyValueGrid`. */
export function knownValues(
  values: [label: string, value: string | null][],
): { label: string; value: string }[] {
  return values.flatMap(([label, value]) => (value === null ? [] : [{ label, value }]));
}
