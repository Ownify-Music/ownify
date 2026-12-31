/** What was measured in a file; null = not known. */
export interface TrackSound {
  /** `unknown`: no request knows the file, only its format is told. */
  state: 'analyzed' | 'pending' | 'unknown';
  codec: string | null;
  bit_depth: number | null;
  sample_rate: number | null;
  bitrate_kbps: number | null;
  loudness_lufs: number | null;
  loudness_range_lu: number | null;
  track_gain: number | null;
  album_gain: number | null;
  track_peak: number | null;
  album_peak: number | null;
  gapless: boolean | null;
  enc_delay: number | null;
  enc_padding: number | null;
  leading_silence_ms: number | null;
  trailing_silence_ms: number | null;
}

export interface TrackFacts {
  id: string;
  title: string | null;
  artist: string | null;
  artist_id: string | null;
  album: string | null;
  album_id: string | null;
  cover_art_id: string | null;
  track_number: number | null;
  disc_number: number | null;
  duration_ms: number | null;
  format: string | null;
  lossy: boolean;
  sound: TrackSound;
  lyrics_status: string | null;
  /** The user's own request that brought the album. */
  request_id: string | null;
  /** null: the file cannot be trimmed, or not by this user. */
  trim: TrimOffer | null;
  /** null: there is neither of the two. */
  singalong: TrackSingalong | null;
}

export interface TrackSingalong {
  /** The lyrics have the time of every word. */
  words: boolean;
  /** There is a copy without the voice. */
  instrumental: boolean;
  may_remove: boolean;
}

export interface SungWord {
  start_ms: number;
  end_ms: number;
  /** With the space after it. */
  text: string;
}

export interface SungLine {
  time_ms: number;
  text: string;
  /** Empty: only the time of the line is known. */
  words: SungWord[];
  /** The translation or the reading under it. */
  second: string | null;
}

export interface TrimOffer {
  track_id: number;
  /** Long silence worth cutting off; null = there is none. */
  leading_ms: number | null;
  trailing_ms: number | null;
}

export interface Waveform {
  duration_ms: number;
  /** The loudest sample of each part, 0–100. */
  peaks: number[];
}

export interface TrimResult {
  duration_ms: number;
  removed_ms: number;
  lyrics_moved: boolean;
}

export interface SilentTrack {
  track_id: number;
  title: string;
  artist: string | null;
  album: string | null;
  leading_ms: number;
  trailing_ms: number;
}

export interface SilentTracks {
  items: SilentTrack[];
}

export interface LyricsLine {
  /** null in plain lyrics. */
  time_ms: number | null;
  /** Empty between verses. */
  text: string;
  translation: string | null;
  /** Names the line in a correction; the same for one sung several times. */
  index: number;
}

/** The whole lyrics; no lines without a lyrics file. */
export interface TrackLyricsText {
  status: string | null;
  kind: 'synced' | 'plain' | null;
  source_language: string | null;
  lines: LyricsLine[];
  /** Names this content of the file. */
  version: string | null;
  editable: boolean;
  /** Somebody corrected a line. */
  edited: boolean;
  /** Its lines have an original and a translation. */
  bilingual: boolean;
}

export interface LyricsLineEdit {
  version: string;
  index: number;
  text: string;
  /** Only where the lyrics have two languages. */
  translation: string | null;
}

/** A track people hear together with another one, and where it is. */
export interface SimilarTrack {
  artist: string;
  title: string;
  cover_url: string | null;
  /** Both set for a track of the library. */
  song_id: string | null;
  album_id: string | null;
  /** The user's own running request for it. */
  request_id: string | null;
}

export interface SimilarTracks {
  /** `pending`: being read, ask again. */
  state: 'ready' | 'pending' | 'failed' | 'off';
  items: SimilarTrack[];
}

/** A track by its names; it may not be in the library. */
export interface TrackName {
  artist: string;
  title: string;
}
