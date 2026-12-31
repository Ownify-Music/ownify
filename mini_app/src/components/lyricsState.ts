import type { Tone } from '../extensions/types';
import type { Translate } from '../i18n/translator';

export interface TrackLyrics {
  status: string;
  /** With a time for every line; null when unknown. */
  synced: boolean | null;
  /** ISO 639-1 code of the original. */
  language: string | null;
}

const TONES: Record<string, Tone> = {
  translated: 'ok',
  translated_low_quality: 'warn',
  untranslated: 'info',
  instrumental: 'idle',
  not_found: 'idle',
  pending: 'idle',
  failed: 'bad',
};

/** Statuses of a track that has lyrics: only these are synced or not. */
const WITH_LYRICS = new Set(['translated', 'translated_low_quality', 'untranslated']);

const RETRYABLE = new Set(['not_found', 'failed', 'pending', 'translated_low_quality']);

/** Whether looking again may bring better lyrics. */
export function canRetryLyrics(status: string): boolean {
  return RETRYABLE.has(status);
}

export function lyricsTone(status: string): Tone {
  return TONES[status] ?? 'idle';
}

/** "Translated · synced · EN". */
export function lyricsCaption(t: Translate, lyrics: TrackLyrics): string {
  const label = lyrics.status in TONES ? t(`lyrics-chip-${lyrics.status}`) : lyrics.status;
  if (!WITH_LYRICS.has(lyrics.status)) return label;
  return [label, lyrics.synced && t('lyrics-synced'), lyrics.language?.toUpperCase()]
    .filter(Boolean)
    .join(' · ');
}
