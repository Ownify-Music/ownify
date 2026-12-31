export interface QueueItem {
  request_id: string;
  status: string;
  artist_name: string | null;
  album_name: string | null;
  request_type: string;
  /** A track request's song. */
  track_title?: string | null;
  percent: number | null;
  created_at: string;
  /** English; `error_code` with `error_params` is what is shown. */
  error: string | null;
  error_code: string | null;
  error_params: Record<string, unknown> | null;
  /** The album the request produced; null before the import. */
  cover_art_id: string | null;
  /** When its files were deleted from the library (history only). */
  deleted_at?: string | null;
}

export interface QueueList {
  items: QueueItem[];
}

/** A request under way, as everybody sees it. */
export interface EveryonesRequest {
  /** Only of one's own request: nobody else may open it. */
  request_id: string | null;
  own: boolean;
  /** Whose it is, when that is somebody else and their name is known. */
  person: string | null;
  status: string;
  request_type: string;
  artist_name: string | null;
  album_name: string | null;
  track_title: string | null;
  percent: number | null;
  created_at: string;
}

export interface EveryonesQueue {
  items: EveryonesRequest[];
  total: number;
}

export interface HistoryItem extends QueueItem {
  /** A failed request that can be sent once more. */
  can_retry: boolean;
}

export interface HistoryList {
  items: HistoryItem[];
  total: number;
}

export interface RequestTrack {
  title: string;
  track_number: number | null;
  disc_number: number | null;
  lyrics_status: string;
  lyrics_kind: string | null;
  // ISO 639-1 code of the fetched lyrics; null when not detected
  source_language: string | null;
  rg_track_gain: number | null;
  rg_album_gain: number | null;
  rg_track_peak: number | null;
  rg_album_peak: number | null;
  loudness_lufs: number | null;
  enc_delay: number | null;
  enc_padding: number | null;
  leading_silence_ms: number | null;
  trailing_silence_ms: number | null;
  audio_analyzed_at: string | null;
  /** Part of the requested set; other tracks are not translated. */
  wanted: boolean;
  /** Audio format of the file (null before import or when unreadable). */
  codec: string | null;
  bit_depth: number | null;
  sample_rate: number | null;
  bitrate_kbps: number | null;
  lossy: boolean;
}

export interface RequestDetail {
  request_id: string;
  status: string;
  artist_name: string | null;
  album_name: string | null;
  source_type: string;
  source_url: string | null;
  request_type: string;
  track_title: string | null;
  parent_request_id: string | null;
  gapless_verified: number | null;
  /** English; `error_code` with `error_params` is what is shown. */
  error: string | null;
  error_code: string | null;
  error_params: Record<string, unknown> | null;
  /** Lowest format of the files, e.g. "FLAC 24/96", "Opus 124". */
  audio_quality: string | null;
  /** True when the files are in a lossy format. */
  lossy: boolean;
  can_retry: boolean;
  /** When its files were deleted from the library. */
  deleted_at?: string | null;
  created_at: string;
  updated_at: string;
  /** The album in the library; null while it is not there. */
  album_id: string | null;
  cover_art_id: string | null;
  untranslated_tracks: number;
  translation_available: boolean;
  tracks: RequestTrack[];
}

export interface RetranslateResult {
  request_id: string;
  status: string;
  reprocessed_tracks: number;
  /** Left as they are: somebody corrected their lyrics. */
  edited_tracks: number;
  skipped_tracks: number;
}

export interface RetryResult {
  request_id: string;
  status: string;
}
