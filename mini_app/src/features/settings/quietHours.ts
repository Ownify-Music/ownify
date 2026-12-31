/** Quiet hours as the backend writes them: `23-08`, or `off`. */
export const QUIET_OFF = 'off';
/** What the switch turns on. */
export const USUAL_NIGHT = '23-08';
const HOURS = 24;

export interface QuietHours {
  from: number;
  to: number;
}

export function parseQuietHours(value: string): QuietHours | null {
  const [from, to] = value.split('-').map(Number);
  return Number.isInteger(from) && Number.isInteger(to) ? { from, to } : null;
}

const pad = (hour: number) => String(hour).padStart(2, '0');

/**
 * The hours with one end changed. They cannot start and end at the same hour:
 * the other end then moves on.
 */
export function withHour(hours: QuietHours, end: keyof QuietHours, hour: number): string {
  const next = { ...hours, [end]: hour };
  if (next.from === next.to) {
    if (end === 'from') next.to = (hour + 1) % HOURS;
    else next.from = (hour + HOURS - 1) % HOURS;
  }
  return `${pad(next.from)}-${pad(next.to)}`;
}
