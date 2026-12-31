import { useQuery } from '@tanstack/react-query';
import { ApiError, tmaGet } from '../api/client';
import { isSearchable } from '../api/search';
import type { TmaAlbumDetail, TmaArtistList, TmaSearchResults } from '../api/types';

/** An album of the library with its songs; `null` asks for none. */
export function useAlbum(id: string | null) {
  return useQuery({
    queryKey: ['album', id],
    queryFn: () => tmaGet<TmaAlbumDetail>(`/albums/${encodeURIComponent(id ?? '')}`),
    enabled: id !== null,
  });
}

export function useArtists() {
  return useQuery({
    queryKey: ['artists'],
    queryFn: () => tmaGet<TmaArtistList>('/artists'),
    staleTime: 60_000,
  });
}

/** Albums, artists and songs by a few letters of their names. */
export function useLibrarySearch(query: string) {
  return useQuery({
    queryKey: ['search-library', query],
    queryFn: () =>
      tmaGet<TmaSearchResults>(`/search-library?q=${encodeURIComponent(query)}`),
    enabled: isSearchable(query),
    // the last results stay while the next ones are on their way
    placeholderData: (previous) => previous,
    staleTime: 60_000,
    retry: (failures, error) =>
      !(error instanceof ApiError && error.status === 429) && failures < 1,
  });
}
