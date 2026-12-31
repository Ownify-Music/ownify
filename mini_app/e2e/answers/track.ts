import type {
  SilentTracks,
  SimilarTracks,
  SungLine,
  TrackFacts,
  TrackLyricsText,
  Waveform,
} from '../../src/api/types';
import { LONG } from './samples';
import type { Situation } from './situation';

export function trackFacts(state: Situation['track']): TrackFacts {
  const known = state === undefined;
  return {
    id: 's-1',
    title: LONG,
    artist: 'An Orchestra With an Equally Long Name',
    artist_id: 'ar-1',
    album: LONG,
    album_id: 'al-2',
    cover_art_id: 'cover-2',
    track_number: 2,
    disc_number: 1,
    duration_ms: 258_000,
    format: 'MP3 320',
    lossy: true,
    sound: {
      state: state ?? 'analyzed',
      codec: 'mp3',
      bit_depth: known ? 24 : null,
      sample_rate: 44_100,
      bitrate_kbps: 2890,
      loudness_lufs: known ? -9.3 : null,
      loudness_range_lu: known ? 6.1 : null,
      track_gain: known ? -8.7 : null,
      album_gain: known ? 2.12 : null,
      track_peak: known ? 1.023 : null,
      album_peak: known ? 0.988 : null,
      gapless: known ? true : null,
      enc_delay: known ? 576 : null,
      enc_padding: known ? 1344 : null,
      leading_silence_ms: known ? 10 : null,
      trailing_silence_ms: known ? 12_440 : null,
    },
    lyrics_status: state === 'unknown' ? null : 'translated',
    request_id: state === 'unknown' ? null : 'r-done',
    trim:
      state === 'unknown'
        ? null
        : { track_id: 5, leading_ms: null, trailing_ms: known ? 12_440 : null },
    singalong:
      state === 'unknown'
        ? null
        : { words: known, instrumental: known, may_remove: true },
  };
}

export const silentTracks: SilentTracks = {
  items: [
    {
      track_id: 5,
      title: LONG,
      artist: 'An Orchestra With an Equally Long Name',
      album: LONG,
      leading_ms: 6100,
      trailing_ms: 724_400,
    },
    {
      track_id: 6,
      title: 'أنت عمري',
      artist: 'أم كلثوم',
      album: null,
      leading_ms: 0,
      trailing_ms: 12_440,
    },
  ],
};

/** A song with a pause, and silence at its end. */
export const waveform: Waveform = {
  duration_ms: 258_000,
  peaks: Array.from({ length: 600 }, (_, i) =>
    i > 570 || (i > 200 && i < 215)
      ? 0
      : Math.round(45 + 35 * Math.abs(Math.sin(i / 23)) + 18 * Math.sin(i * 7.3)),
  ),
};

const VERSE: [string, string | null][] = [
  ['Karma police, arrest this man', 'Полиция кармы, арестуйте этого человека'],
  ['風をあつめて (kaze o atsumete)', 'Collecting the wind and a line that does not fit into one row'],
  ['', null],
  ['أنت عمري', 'You are my life'],
  ['La la la', null],
];

/** Two of the lines without the times of their words, the way files come. */
export const sungLines: SungLine[] = Array.from({ length: 40 }, (_, index) => {
  const [text, second] = VERSE[index % VERSE.length];
  const time_ms = 5000 + index * 6000;
  const words = index % VERSE.length > 2 ? [] : (text.match(/\S+\s*/g) ?? []);
  return {
    time_ms,
    text,
    words: words.map((word, at) => ({
      start_ms: time_ms + at * 600,
      end_ms: time_ms + at * 600 + 550,
      text: word,
    })),
    second,
  };
});

export function trackLyrics({ track, lyrics, edited }: Situation): TrackLyricsText {
  const none = track === 'unknown' || lyrics !== undefined;
  return {
    status: track === 'unknown' ? null : (lyrics ?? 'translated'),
    kind: none ? null : 'synced',
    source_language: none ? null : 'en',
    lines: none
      ? []
      : Array.from({ length: 40 }, (_, index) => ({
          time_ms: 5000 + index * 16_000,
          text: VERSE[index % VERSE.length][0],
          translation: VERSE[index % VERSE.length][1],
          index,
        })),
    version: none ? null : 'v1',
    editable: !none,
    edited: edited === true,
    bilingual: !none,
  };
}

const NEIGHBOURS: [string, string, Partial<SimilarTracks['items'][number]>][] = [
  ['Portishead', 'Glory Box', { song_id: 's-2', album_id: 'al-1' }],
  ['An Orchestra With an Equally Long Name', LONG, {}],
  ['Кино', 'Звезда по имени Солнце', { request_id: 'r-done' }],
  ['はっぴいえんど', '風をあつめて', { cover_url: null }],
  ['فيروز', 'أنت عمري', {}],
  ['Zero 7', 'In the Waiting Line', {}],
];

export function similarTracks(state: Situation['similar']): SimilarTracks {
  return {
    state: state ?? 'ready',
    items: state
      ? []
      : NEIGHBOURS.map(([artist, title, more], index) => ({
          artist,
          title,
          cover_url: `/api/v1/tma/cover-art?id=cover-${index + 3}`,
          song_id: null,
          album_id: null,
          request_id: null,
          ...more,
        })),
  };
}
