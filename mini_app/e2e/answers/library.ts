import type {
  ArtistProfile,
  DeletionPreview,
  InboxStatus,
  TmaAlbumDetail,
  TmaAlbumSummary,
  TmaArtist,
  TmaSearchResults,
} from '../../src/api/types';
import { LONG, LYRICS, TITLES } from './samples';
import type { Situation } from './situation';

export function inbox(situation: Situation): InboxStatus {
  const running = situation.inbox === 'running';
  const files = (name: string) => `Музыка (старый диск)/${name}`;
  return {
    running,
    folder: '/data/import',
    strategy: 'hardlink',
    translate: false,
    files_enabled: true,
    report:
      situation.inbox === 'new'
        ? null
        : {
            id: 'i-1',
            dry_run: running,
            state: running ? 'running' : 'cancelled',
            current: running ? files(LONG) : null,
            files_total: 12_840,
            files_done: 4_711,
            settling: 12,
            counts: running ? {} : { imported: 4_120, present: 583, conflict: 1 },
            left_total: running ? 0 : 5,
            albums: running
              ? []
              : [
                  {
                    artist_name: 'An Orchestra With an Equally Long Name',
                    album_name: LONG,
                    title: null,
                    target: 'a',
                    tracks: 12,
                  },
                  {
                    artist_name: 'Кино',
                    album_name: null,
                    title: 'Кукушка',
                    target: 'b',
                    tracks: 1,
                  },
                ],
            left: running
              ? []
              : ['conflict', 'unknown', 'unreadable', 'not_replaced', 'failed'].map(
                  (outcome, index) => ({
                    path: files(`${index + 1} - ${outcome}_averyveryverylongfilename.mp3`),
                    outcome,
                    existing: outcome === 'conflict' ? 'Кино/Группа крови/01.flac' : null,
                  }),
                ),
            recognition_failed: !running,
          },
  };
}

const NAMES: [string, string][] = [
  ['Группа крови', 'Кино'],
  ['Kid A', 'Radiohead'],
  [LONG, 'An Orchestra With an Equally Long Name'],
  ['風街ろまん', 'はっぴいえんど'],
  ['أنت عمري', 'أم كلثوم'],
  ['Donaudampfschifffahrtsgesellschaftskapitän', 'Tonträger'],
  ['45', 'Can'],
];

export const albums: TmaAlbumSummary[] = Array.from({ length: 36 }, (_, index) => {
  const [name, artist] = NAMES[index % NAMES.length];
  return {
    id: `al-${index}`,
    name,
    artist,
    artist_id: 'ar-1',
    year: index % 5 === 4 ? null : 1970 + index,
    track_count: 7,
    duration_ms: 4_460_000,
    cover_art_id: index % 6 === 5 ? null : `cover-${index}`,
    genre: 'Alternative Rock',
    quality: (['hires', 'lossless', 'lossy', null] as const)[index % 4],
    format: ['FLAC 24/96', 'FLAC 16/44.1', 'MP3 320', null][index % 4],
  };
});

export const artists: TmaArtist[] = [
  '1000 мелочей', 'ABBA', 'An Orchestra With an Equally Long Name', 'Björk',
  'Radiohead', 'Кино', 'أم كلثوم', 'はっぴいえんど',
].map((name, index) => ({
  id: `ar-${index}`,
  name,
  album_count: [1, 2, 5, 11, 21, 3, 100, 0][index],
  cover_art_id: index % 3 === 2 ? null : `cover-${index}`,
})); // prettier-ignore

export const album: TmaAlbumDetail = {
  ...albums[2],
  quality: 'lossless',
  format: 'FLAC 16/44.1',
  request_id: 'r-done',
  registered_by_scan: false,
  gapless: true,
  size_bytes: 421_000_000,
  songs: TITLES.map((title, index) => ({
    id: `s-${index}`,
    title,
    track_number: index < 4 ? index + 1 : index - 3,
    disc_number: index < 4 ? 1 : 2,
    duration_ms: 187_000 + index * 71_000,
    suffix: 'flac',
    bit_rate: 900,
    size_bytes: 60_000_000,
    format: index === 1 ? 'MP3 320' : 'FLAC 16/44.1',
    lyrics_status: LYRICS[index],
    source_language: 'en',
    synced: index % 2 === 0,
    track_id: index === 5 ? null : index + 1,
  })),
};

export const found: TmaSearchResults = {
  artists: artists.slice(2, 4),
  albums: albums.slice(1, 3),
  songs: [
    {
      id: 's-1',
      title: LONG,
      artist: 'Radiohead',
      artist_id: 'ar-1',
      album: 'Kid A',
      album_id: 'al-1',
      duration_ms: 1,
    },
  ],
};

export const genres = [
  'Alternative Rock',
  'neoclassical dark ambient drone and something else',
  'Post-Punk',
  'Электроника',
  'موسيقى عربية',
].map((name, index) => ({ name, albums: 90 - index, tracks: 900 - index }));

export function artistProfile(state: Situation['artist']): ArtistProfile {
  const known = state === undefined;
  return {
    state: state ?? 'ready',
    name: artists[2].name,
    mbid: known ? 'm-1' : null,
    library_id: 'ar-1',
    albums_in_library: 5,
    genres: known ? ['post-punk', 'new wave', 'neoclassical dark ambient', 'rock'] : [],
    biography: known
      ? {
          // English on every page: also from right to left
          text: 'The orchestra was founded in 1981 by a violinist, a poet and (later) others. '
            .repeat(9)
            .concat('\nIt still plays.'),
          language: 'en',
          url: 'https://en.wikipedia.org/wiki/Orchestra',
          license: 'CC BY-SA 4.0',
        }
      : null,
    similar: known
      ? [
          { name: 'Кино', mbid: 'm-2', library_id: 'ar-5' },
          { name: 'أم كلثوم', mbid: 'm-3', library_id: 'ar-6' },
          { name: LONG, mbid: 'm-4', library_id: null },
          { name: 'はっぴいえんど', mbid: 'm-5', library_id: null },
        ]
      : [],
  };
}

export const deletionPreview: DeletionPreview = {
  items: albums.slice(0, 7).map(({ id, name, artist }) => ({
    kind: 'album',
    id,
    title: name,
    artist,
    tracks: 11,
  })),
  tracks: 77,
  free_bytes: 1_288_490_188,
  shared_bytes: 421_000_000,
  unknown_tracks: 2,
  requested_by_others: true,
};
