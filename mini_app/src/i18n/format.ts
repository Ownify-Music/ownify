/** Numbers, sizes, times and names in the user's language, through `Intl`. */
import { useMemo } from 'react';
import { useI18n } from './I18nProvider';
import { intlLocale } from './translator';

const SIZE_UNITS = ['byte', 'kilobyte', 'megabyte', 'gigabyte', 'terabyte'];
const SIZE_STEP = 1024;

const RELATIVE_UNITS: [Intl.RelativeTimeFormatUnit, number][] = [
  ['year', 31_536_000],
  ['month', 2_592_000],
  ['week', 604_800],
  ['day', 86_400],
  ['hour', 3600],
  ['minute', 60],
];

export interface Format {
  number: (value: number) => string;
  /** A measured value with this many digits after the point. */
  decimal: (value: number, digits: number) => string;
  /** A share of one, "30%". */
  percent: (share: number) => string;
  /** Dollars; less than a cent shows its first digits, "$0.0041". */
  money: (value: number) => string;
  /** A number of bytes in the largest fitting unit. */
  size: (bytes: number) => string;
  /** A playing time, "3:07" or "1:02:03"; written alike in every language. */
  duration: (ms: number) => string;
  /** How long an album is, "42 min" or "1 hr 12 min"; empty for nothing. */
  playingTime: (ms: number | null) => string;
  /** How long ago an ISO time was; empty for something that is no time. */
  relativeTime: (iso: string, now?: number) => string;
  date: (iso: string) => string;
  /** `23` as a time of day: "23:00" or "11 PM". */
  hour: (hour: number) => string;
  /** The name of the language with this ISO code, written as a label begins. */
  languageName: (code: string) => string;
}

function duration(ms: number): string {
  const seconds = Math.max(0, Math.round(ms / 1000));
  const pad = (value: number) => String(value).padStart(2, '0');
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  return hours > 0
    ? `${hours}:${pad(minutes)}:${pad(seconds % 60)}`
    : `${minutes}:${pad(seconds % 60)}`;
}

export function createFormat(locale: string): Format {
  const tag = intlLocale(locale);
  const numbers = new Intl.NumberFormat(tag);
  const relative = new Intl.RelativeTimeFormat(tag, { numeric: 'auto' });
  const dates = new Intl.DateTimeFormat(tag, { dateStyle: 'medium' });
  const hours = new Intl.DateTimeFormat(tag, { timeStyle: 'short' });
  const names = new Intl.DisplayNames(tag, { type: 'language' });

  return {
    number: (value) => numbers.format(value),
    decimal: (value, digits) =>
      new Intl.NumberFormat(tag, {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      }).format(value),
    percent: (share) =>
      new Intl.NumberFormat(tag, { style: 'percent' }).format(share),
    money: (value) =>
      new Intl.NumberFormat(tag, {
        style: 'currency',
        currency: 'USD',
        ...(value > 0 && value < 0.01 ? { maximumSignificantDigits: 2 } : {}),
      }).format(value),
    size: (bytes) => {
      let value = bytes;
      let index = 0;
      while (value >= SIZE_STEP && index < SIZE_UNITS.length - 1) {
        value /= SIZE_STEP;
        index += 1;
      }
      return new Intl.NumberFormat(tag, {
        style: 'unit',
        unit: SIZE_UNITS[index],
        unitDisplay: 'short',
        maximumFractionDigits: value < 10 && index > 0 ? 1 : 0,
      }).format(value);
    },
    duration,
    playingTime: (ms) => {
      const minutes = Math.round((ms ?? 0) / 60_000);
      const part = (value: number, unit: string) =>
        value > 0
          ? new Intl.NumberFormat(tag, {
              style: 'unit',
              unit,
              unitDisplay: 'short',
            }).format(value)
          : '';
      return [part(Math.floor(minutes / 60), 'hour'), part(minutes % 60, 'minute')]
        .filter(Boolean)
        .join(' ');
    },
    relativeTime: (iso, now = Date.now()) => {
      const then = new Date(iso).getTime();
      if (Number.isNaN(then)) return '';
      const seconds = Math.min(0, Math.round((then - now) / 1000));
      const unit = RELATIVE_UNITS.find(([, size]) => -seconds >= size);
      return unit
        ? relative.format(Math.ceil(seconds / unit[1]), unit[0])
        : relative.format(0, 'second');
    },
    date: (iso) => {
      const then = new Date(iso);
      return Number.isNaN(then.getTime()) ? '' : dates.format(then);
    },
    hour: (hour) => hours.format(new Date(2026, 0, 1, hour)),
    languageName: (code) => {
      try {
        const name = names.of(code) ?? code;
        return name.charAt(0).toLocaleUpperCase(tag) + name.slice(1);
      } catch {
        return code; // not a language tag
      }
    },
  };
}

export function useFormat(): Format {
  const { locale } = useI18n();
  return useMemo(() => createFormat(locale), [locale]);
}
