import { useQuery } from '@tanstack/react-query';
import { tmaPost } from '../api/client';
import type { TrackName } from '../api/types';

/** The most tracks the server looks up at once. */
const LIMIT = 50;

/**
 * For every track the id of the library's album that has it: `null` when it is
 * not owned, `undefined` until the answer (and when the library is down).
 */
export function useLibraryLookup(tracks: TrackName[]): (string | null | undefined)[] {
  const asked = tracks.slice(0, LIMIT).map(({ artist, title }) => ({ artist, title }));
  const query = useQuery({
    queryKey: ['library-lookup', asked],
    queryFn: () =>
      tmaPost<{ found: (string | null)[] }>('/library/lookup', { tracks: asked }),
    enabled: asked.length > 0,
    staleTime: 60_000,
  });
  return tracks.map((_, index) => query.data?.found[index]);
}
