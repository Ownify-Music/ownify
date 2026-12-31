import type {
  EveryonesRequest,
  HistoryItem,
  QueueItem,
  RequestDetail,
  RequestTrack,
} from '../../src/api/types';
import { ago, LONG, LYRICS, TITLES } from './samples';

function queueItem(id: string, status: string, extra: object = {}): QueueItem {
  return {
    request_id: id,
    status,
    artist_name: 'Radiohead',
    album_name: 'Kid A',
    request_type: 'album',
    track_title: null,
    percent: null,
    created_at: ago(3),
    error: null,
    error_code: null,
    error_params: null,
    cover_art_id: null,
    ...extra,
  };
}

export const working = queueItem('r-lyrics', 'processing_lyrics', {
  album_name: LONG,
  cover_art_id: 'cover-2',
  percent: 64,
});

export const failed: HistoryItem = {
  ...queueItem('r-failed', 'failed', { error_code: 'unexpected', created_at: ago(50) }),
  can_retry: true,
};

export const everyones: EveryonesRequest[] = [
  [working.request_id, null, 'processing_lyrics', 'First Album', null],
  [null, 'Alexandrina', 'importing', LONG, 63],
  [null, null, 'queued', 'Second Album', null],
].map(([request_id, person, status, album_name, percent]) => ({
  ...(queueItem('', '') as object),
  request_id,
  own: request_id !== null,
  person,
  status,
  album_name,
  track_title: null,
  percent,
})) as EveryonesRequest[];

export const gone = queueItem('r-gone', 'completed', { deleted_at: ago(2) });

export const history: HistoryItem[] = [
  { ...queueItem('r-done', 'completed', { cover_art_id: 'cover-1' }), can_retry: false },
  failed,
  { ...queueItem('r-part', 'completed_partial', { album_name: LONG }), can_retry: false },
  { ...gone, can_retry: false },
  { ...queueItem('r-stop', 'cancelled', { created_at: ago(900) }), can_retry: false },
];

export const tracks: RequestTrack[] = TITLES.map((title, index) => ({
  title,
  track_number: index + 1,
  disc_number: 1,
  lyrics_status: LYRICS[index],
  lyrics_kind: index % 2 === 0 ? 'synced' : 'plain',
  source_language: 'en',
  rg_track_gain: -8.7,
  rg_album_gain: -8.12,
  rg_track_peak: 0.988,
  rg_album_peak: 1,
  loudness_lufs: -9.3,
  enc_delay: 576,
  enc_padding: 1344,
  leading_silence_ms: 10,
  trailing_silence_ms: 12_440,
  audio_analyzed_at: ago(1),
  wanted: index !== 2,
  codec: index === 1 ? 'mp3' : 'flac',
  bit_depth: index === 1 ? null : 16,
  sample_rate: 44_100,
  bitrate_kbps: index === 1 ? 320 : 900,
  lossy: index === 1,
}));

export function requestDetail(item: QueueItem, extra: object = {}): RequestDetail {
  const done = ['completed', 'processing_lyrics'].includes(item.status);
  return {
    ...item,
    track_title: item.track_title ?? null,
    source_type: 'link',
    source_url: null,
    parent_request_id: null,
    gapless_verified: done ? 1 : null,
    audio_quality: done ? 'FLAC 16/44.1' : null,
    lossy: false,
    can_retry: item.status === 'failed',
    updated_at: ago(0),
    album_id: done ? 'al-2' : null,
    untranslated_tracks: done ? 1 : 0,
    translation_available: true,
    tracks: done ? tracks : [],
    ...extra,
  };
}

/** What a module makes its own answers from. */
export const coreData = { failed, queueItem, requestDetail };

export type CoreData = typeof coreData;
