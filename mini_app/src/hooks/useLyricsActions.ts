import { useMutation } from '@tanstack/react-query';
import { ApiError, tmaPost } from '../api/client';
import type { RetranslateResult } from '../api/types';
import { useErrorText } from '../i18n/useErrorText';
import { useT } from '../i18n/useT';
import { useToast } from '../providers/ToastProvider';
import { useInvalidate } from './useInvalidate';
import { QUEUE_KEY } from './useQueue';
import { SETTINGS_KEY } from './useUserSettings';

export interface LyricsRun {
  /** ISO 639-1 code; the user's own lyrics language without it. */
  language?: string;
  /** Also the tracks whose translation is fine. */
  force?: boolean;
  /** Only these (`track_id` of the album's songs). */
  tracks?: number[];
}

const requestQuery = (requestId: string) => `/requests/${encodeURIComponent(requestId)}`;

/** What a lyrics run changes: the pages that show its tracks. */
function useLyricsRefresh(requestId: string) {
  const invalidate = useInvalidate();
  return () =>
    invalidate([
      ['request', requestId],
      ['album'],
      ['track'],
      QUEUE_KEY,
      SETTINGS_KEY,
    ]);
}

/** Run the lyrics of a request's tracks again; a toast says what happens. */
export function useLyricsRun(requestId: string) {
  const t = useT();
  const toast = useToast();
  const errorText = useErrorText();
  const refresh = useLyricsRefresh(requestId);
  return useMutation({
    mutationFn: (run: LyricsRun) =>
      tmaPost<RetranslateResult>(`${requestQuery(requestId)}/retranslate`, run),
    onSuccess: (result) =>
      toast(
        [
          t('lyrics-run-started', { count: result.reprocessed_tracks }),
          result.edited_tracks > 0 &&
            t('lyrics-edited-left', { count: result.edited_tracks }),
        ]
          .filter(Boolean)
          .join(' · '),
      ),
    onError: (error) => toast(errorText(error)),
    onSettled: refresh,
  });
}

/** The search was refused: it would replace what somebody corrected. */
export function isLyricsEdited(error: unknown): boolean {
  return error instanceof ApiError && error.code === 'lyrics_edited';
}

/** The same for one track, by its number; corrected lyrics only with `replace`. */
export function useTrackLyricsRun(requestId: string) {
  const t = useT();
  const toast = useToast();
  const errorText = useErrorText();
  const refresh = useLyricsRefresh(requestId);
  return useMutation({
    mutationFn: ({ number, replace = false }: { number: number; replace?: boolean }) =>
      tmaPost<unknown>(`${requestQuery(requestId)}/tracks/${number}/retry-lyrics`, {
        replace_edited: replace,
      }),
    onSuccess: () => toast(t('lyrics-run-started', { count: 1 })),
    onError: (error) => {
      if (!isLyricsEdited(error)) toast(errorText(error));
    },
    onSettled: refresh,
  });
}
