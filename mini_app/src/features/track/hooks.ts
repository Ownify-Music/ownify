import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { tmaDelete, tmaGet, tmaPatch } from '../../api/client';
import type {
  LyricsLineEdit,
  SimilarTracks,
  SungLine,
  TrackFacts,
  TrackLyricsText,
} from '../../api/types';
import { useInvalidate } from '../../hooks/useInvalidate';
import { usePendingQuery } from '../../hooks/usePendingQuery';

/** A track of the library in the API. */
export const trackQuery = (id: string) => `/tracks/${encodeURIComponent(id)}`;

export function useTrack(id: string) {
  return useQuery({
    queryKey: ['track', id],
    queryFn: () => tmaGet<TrackFacts>(trackQuery(id)),
  });
}

const RUN_POLL_MS = 5000;

/** The whole lyrics; read again while they are being looked for. */
export function useTrackLyrics(id: string) {
  return useQuery({
    queryKey: ['track', id, 'lyrics'],
    queryFn: () => tmaGet<TrackLyricsText>(`${trackQuery(id)}/lyrics`),
    refetchInterval: ({ state }) =>
      state.data?.status === 'pending' ? RUN_POLL_MS : false,
  });
}

/** The lines with the times of their words; none when nobody knows them. */
export function useSungLines(id: string) {
  return useQuery({
    queryKey: ['track', id, 'words'],
    queryFn: () => tmaGet<{ lines: SungLine[] }>(`${trackQuery(id)}/words`),
  });
}

export type SingPart = 'words' | 'instrumental';

/** Removes the times of the words, or the copy without the voice. */
export function useSingRemoval(id: string, onDone: () => void) {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (part: SingPart) => tmaDelete(`${trackQuery(id)}/${part}`),
    onSuccess: onDone,
    onSettled: () => invalidate([['track', id], ['album']]),
  });
}

/** Correct one line; the answer is the whole lyrics as they are now. */
export function useLineEdit(id: string) {
  const client = useQueryClient();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (edit: LyricsLineEdit) =>
      tmaPatch<TrackLyricsText>(`${trackQuery(id)}/lyrics`, edit),
    onSuccess: (lyrics) => {
      client.setQueryData(['track', id, 'lyrics'], lyrics);
      // a doubtful translation counts as a good one now
      invalidate([['album'], ['request']]);
    },
  });
}

const SIMILAR_POLL_MS = 3000;

/** Similar tracks; `waiting` while the server reads them. */
export function useSimilarTracks(id: string) {
  const { data, waiting } = usePendingQuery<SimilarTracks>(
    ['track', id, 'similar'],
    `${trackQuery(id)}/similar`,
    SIMILAR_POLL_MS,
  );
  return { tracks: data?.items ?? [], waiting };
}
