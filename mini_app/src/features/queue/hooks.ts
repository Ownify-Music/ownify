import { useInfiniteQuery, useMutation, useQuery } from '@tanstack/react-query';
import { tmaGet, tmaPost } from '../../api/client';
import type { HistoryList, RequestDetail, RetryResult } from '../../api/types';
import { useInvalidate } from '../../hooks/useInvalidate';
import { usePollInterval } from '../../hooks/useLive';
import { QUEUE_KEY } from '../../hooks/useQueue';
import { useErrorText } from '../../i18n/useErrorText';
import { useT } from '../../i18n/useT';
import { useToast } from '../../providers/ToastProvider';

export const QUEUE_POLL_MS = 5000;
const HISTORY_PAGE = 20;

const FINAL_STATUSES = new Set(['completed', 'completed_partial', 'failed', 'cancelled']);

export function isFinal(status: string): boolean {
  return FINAL_STATUSES.has(status);
}

export const HISTORY_STATUSES = [
  'completed',
  'completed_partial',
  'failed',
  'cancelled',
] as const;
export type HistoryStatus = (typeof HISTORY_STATUSES)[number];

/** The latest finished requests, below the active ones. */
export function useRecentlyFinished(count: number) {
  return useQuery({
    queryKey: ['history', 'recent', count],
    queryFn: async () => {
      // active requests are in the history as well
      const { items } = await tmaGet<HistoryList>(`/history?limit=${count * 4}`);
      return items.filter((item) => isFinal(item.status)).slice(0, count);
    },
  });
}

export function useHistory(words: string, status: HistoryStatus | null) {
  return useInfiniteQuery({
    queryKey: ['history', 'pages', words, status],
    initialPageParam: 0,
    queryFn: ({ pageParam }) => {
      const query = new URLSearchParams({
        limit: String(HISTORY_PAGE),
        offset: String(pageParam),
        ...(words && { q: words }),
        ...(status && { status }),
      });
      return tmaGet<HistoryList>(`/history?${query}`);
    },
    getNextPageParam: (last, pages) => {
      const read = pages.length * HISTORY_PAGE;
      return read < last.total ? read : undefined;
    },
  });
}

export function useRequest(requestId: string) {
  const interval = usePollInterval(QUEUE_POLL_MS);
  return useQuery({
    queryKey: ['request', requestId],
    queryFn: () => tmaGet<RequestDetail>(`/requests/${encodeURIComponent(requestId)}`),
    // follow a request in progress (an answer given in the bot, a new run)
    refetchInterval: (query) =>
      isFinal(query.state.data?.status ?? '') ? false : interval,
  });
}

/** Send a failed request once more: it goes on as a new one. */
export function useRetry(onStarted?: (requestId: string) => void) {
  const t = useT();
  const toast = useToast();
  const errorText = useErrorText();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (requestId: string) =>
      tmaPost<RetryResult>(`/requests/${encodeURIComponent(requestId)}/retry`, {}),
    onSuccess: (result) => {
      toast(t('request-retried'));
      onStarted?.(result.request_id);
    },
    onError: (error) => toast(errorText(error)),
    onSettled: () => invalidate([QUEUE_KEY, ['history'], ['request']]),
  });
}
