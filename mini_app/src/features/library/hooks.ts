import { useInfiniteQuery, useQuery } from '@tanstack/react-query';
import { tmaGet } from '../../api/client';
import { itemsOnce } from '../../api/pages';
import { wasDeleted } from '../../hooks/useDeletion';
import type {
  ArtistProfile,
  GenreList,
  QualityClass,
  TmaAlbumList,
  TmaAlbumSummary,
  TmaArtistDetail,
  TmaSong,
} from '../../api/types';
import { usePendingQuery } from '../../hooks/usePendingQuery';

const PAGE_SIZE = 30;

export const ALBUM_ORDERS = [
  'newest',
  'recent',
  'frequent',
  'random',
  'alphabeticalByName',
] as const;
export type AlbumOrder = (typeof ALBUM_ORDERS)[number];

export const QUALITIES: QualityClass[] = ['hires', 'lossless', 'lossy'];

/** The albums of all pages; one a later page repeats shows once. */
export function uniqueAlbums(pages: TmaAlbumList[]): TmaAlbumSummary[] {
  return itemsOnce(pages, (album) => album.id).filter((album) => !wasDeleted(album.id));
}

/** Where the next page starts; nothing when the last one brought no new album. */
export function nextOffset(pages: TmaAlbumList[]): number | undefined {
  const last = pages[pages.length - 1];
  if (!last || last.items.length < PAGE_SIZE) return undefined;
  // "random" has no end: every page is drawn from the whole library
  const before = uniqueAlbums(pages.slice(0, -1)).length;
  return uniqueAlbums(pages).length > before ? pages.length * PAGE_SIZE : undefined;
}

/** The albums in an order; those of a genre are always listed by name. */
export function useAlbums(
  order: AlbumOrder,
  quality: QualityClass | null,
  genre: string | null,
) {
  return useInfiniteQuery({
    queryKey: genre ? ['albums', 'genre', genre, quality] : ['albums', order, quality],
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      tmaGet<TmaAlbumList>(
        `/albums?type=${order}&size=${PAGE_SIZE}&offset=${pageParam}${
          quality ? `&quality=${quality}` : ''
        }${genre ? `&genre=${encodeURIComponent(genre)}` : ''}`,
      ),
    getNextPageParam: (_, pages) => nextOffset(pages),
    // coming back from an album finds the same list; "random" stays as drawn
    staleTime: order === 'random' && !genre ? Infinity : 60_000,
  });
}

/** Every genre of the files, by name. */
export function useGenres() {
  return useQuery({
    queryKey: ['genres'],
    queryFn: () => tmaGet<GenreList>('/genres'),
    staleTime: 600_000,
  });
}

export function useArtist(id: string) {
  return useQuery({
    queryKey: ['artist', id],
    queryFn: () => tmaGet<TmaArtistDetail>(`/artists/${encodeURIComponent(id)}`),
  });
}

const ABOUT_POLL_MS = 2000;

/** Biography, genres and similar artists; `waiting` while more may come. */
export function useArtistAbout(id: string) {
  const { data, waiting } = usePendingQuery<ArtistProfile>(
    ['artist', id, 'about'],
    `/artists/${encodeURIComponent(id)}/about`,
    ABOUT_POLL_MS,
    600_000,
  );
  return { profile: data, waiting };
}

/** Its lyrics are in the original only. */
export const isUntranslated = (song: TmaSong) => song.lyrics_status === 'untranslated';
