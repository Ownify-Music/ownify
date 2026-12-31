export interface TmaArtist {
  id: string;
  name: string;
  album_count: number;
  cover_art_id: string | null;
}

/** What the files of an album are: better than a CD, like a CD, or lossy. */
export type QualityClass = 'hires' | 'lossless' | 'lossy';

export interface TmaAlbumSummary {
  id: string;
  name: string;
  artist: string | null;
  artist_id: string | null;
  year: number | null;
  track_count: number | null;
  duration_ms: number | null;
  cover_art_id: string | null;
  genre: string | null;
  /** Null when no request brought the album. */
  quality: QualityClass | null;
  /** The lowest format of its files, e.g. "FLAC 24/96". */
  format: string | null;
}

export interface TmaSong {
  id: string;
  title: string;
  track_number: number | null;
  duration_ms: number | null;
  suffix: string | null;
  bit_rate: number | null;
  size_bytes: number | null;
  disc_number: number | null;
  format: string | null;
  /** The lyrics fields are null when no request knows the song. */
  lyrics_status: string | null;
  source_language: string | null;
  synced: boolean | null;
  /** Its row in the album's `request_id`; null for a track of another request. */
  track_id: number | null;
}

export interface TmaAlbumDetail extends TmaAlbumSummary {
  /** The user's own request that brought the album. */
  request_id: string | null;
  /** The library scan found the files, nothing was requested. */
  registered_by_scan: boolean;
  gapless: boolean | null;
  size_bytes: number | null;
  songs: TmaSong[];
}

export interface TmaArtistDetail {
  id: string;
  name: string;
  album_count: number;
  cover_art_id: string | null;
  albums: TmaAlbumSummary[];
}

/** A genre of the files. */
export interface Genre {
  name: string;
  albums: number;
  tracks: number;
}

export interface GenreList {
  items: Genre[];
}

/** The library in numbers; null for what could not be read. */
export interface LibraryStats {
  artists: number | null;
  albums: number | null;
  tracks: number | null;
  size_bytes: number | null;
  lyrics: {
    translated: number;
    synced: number;
    plain: number;
    instrumental: number;
  } | null;
  /** The largest ones. */
  genres: Genre[] | null;
}

/** `GET /tma/weekly-album` */
export interface WeeklyAlbum {
  album: TmaAlbumSummary | null;
}

export interface ArtistBiography {
  text: string;
  /** ISO 639-1: the reader's language or English. */
  language: string;
  url: string;
  license: string;
}

export interface SimilarArtist {
  name: string;
  mbid: string;
  /** Null when the library has nothing of the artist. */
  library_id: string | null;
}

/** What open databases know about an artist of the library. */
export interface ArtistProfile {
  /** `pending`: parts are still being read; `unknown`, `disabled`: nothing. */
  state: 'ready' | 'pending' | 'unknown' | 'disabled';
  name: string;
  mbid: string | null;
  library_id: string | null;
  albums_in_library: number;
  genres: string[];
  biography: ArtistBiography | null;
  /** Artists of the library first. */
  similar: SimilarArtist[];
}

export interface TmaSongSearch {
  id: string;
  title: string;
  artist: string;
  artist_id: string;
  album: string;
  album_id: string;
  duration_ms: number | null;
}

export interface TmaSearchResults {
  artists: TmaArtist[];
  albums: TmaAlbumSummary[];
  songs: TmaSongSearch[];
}

export interface TmaAlbumList {
  items: TmaAlbumSummary[];
  offset: number;
  size: number;
}

export interface TmaArtistList {
  items: TmaArtist[];
  total: number;
}

export interface LibraryScanResult {
  registered: number;
  settling: number;
  albums: { artist_name: string | null; album_name: string | null }[];
  finished_at: number | null;
}

/** `GET /tma/library/scan`: a running scan and the latest finished one. */
export interface LibraryScanStatus {
  running: boolean;
  last: LibraryScanResult | null;
}
