/** `GET /tma/storage`: the disk of the library and what takes it. */
export interface StorageView {
  total_bytes: number | null;
  free_bytes: number | null;
  low: boolean;
  warn_below_bytes: number;
  /** 0: only on start and on demand */
  scan_interval_hours: number;
  areas: { name: string; bytes: number; cleanable_bytes: number }[];
  /** Only the owner of the server may. */
  can_clean_up: boolean;
}

/** Calls of the language model; no cost while the server knows no prices. */
export interface Use {
  calls: number;
  tokens: number;
  cost_usd: number | null;
}

export interface UseByPeriod {
  today: Use;
  week: Use;
  month: Use;
}

/** Everybody together; the lists are of this month, the largest first. */
export interface ServerUse extends UseByPeriod {
  budget_usd: number | null;
  spent_today_usd: number | null;
  /** The budget is spent: nothing is translated until tomorrow. */
  paused: boolean;
  people: { telegram_user_id: number; name: string | null; use: Use }[];
  extensions: { name: string; use: Use }[];
  models: { name: string; use: Use }[];
}

/** `GET /tma/usage`; `server` is for administrators. */
export interface UsageView {
  own: UseByPeriod;
  server: ServerUse | null;
}

/** What the translation of one track takes on average. */
export type TranslationEstimate = Use;

export interface CheckView {
  name: string;
  /** A proper name; without one there is a text for `name`. */
  label: string | null;
  extension: string | null;
  state: 'ok' | 'off' | 'warning' | 'failed';
  code: string | null;
  params: Record<string, unknown>;
}

/** `GET /tma/checks`: the configuration check. */
export interface ChecksView {
  problems: number;
  items: CheckView[];
}
