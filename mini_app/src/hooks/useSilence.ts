import { useMutation, useQuery } from '@tanstack/react-query';
import { tmaDelete, tmaGet, tmaPost } from '../api/client';
import type { SilentTracks, TrimResult } from '../api/types';
import { useFormat } from '../i18n/format';
import { useT } from '../i18n/useT';
import { useInvalidate } from './useInvalidate';

export const SILENCE_KEY = ['silence'];

/** Navidrome scans after a cut: the length is read again meanwhile. */
const REREAD_AFTER_MS = [4000, 14_000, 25_000];

/** Reads again what a cut changes, also after the scan of the library. */
export function useTrimRefresh(): () => void {
  const invalidate = useInvalidate();
  return () =>
    invalidate([SILENCE_KEY, ['track'], ['album'], ['request']], REREAD_AFTER_MS);
}

/** Tracks with long silence the user may trim. */
export function useSilentTracks() {
  return useQuery({
    queryKey: SILENCE_KEY,
    queryFn: () => tmaGet<SilentTracks>('/silence'),
  });
}

export const trimSilence = (trackId: number) =>
  tmaPost<TrimResult>(`/silence/${trackId}`, {});

/** Leaves the silence of a track: it is not offered again. */
export function useLeaveSilence(onError: (error: unknown) => void) {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (trackId: number) => tmaDelete(`/silence/${trackId}`),
    onError,
    onSettled: () => invalidate([SILENCE_KEY, ['track']]),
  });
}

/** Shorter silence at an end is not worth a word. */
const TOLD_MS = 1000;

/** How long the silence at each end of a track is, in words. */
export function useSilenceTexts() {
  const t = useT();
  const format = useFormat();
  return (track: { leading_ms: number | null; trailing_ms: number | null }): string[] =>
    (
      [
        ['silence-at-start', track.leading_ms],
        ['silence-at-end', track.trailing_ms],
      ] as const
    ).flatMap(([text, ms]) =>
      ms !== null && ms >= TOLD_MS ? [t(text, { length: format.duration(ms) })] : [],
    );
}
