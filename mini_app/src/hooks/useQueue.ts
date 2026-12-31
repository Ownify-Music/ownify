import { useQuery } from '@tanstack/react-query';
import { tmaGet } from '../api/client';
import type { QueueList } from '../api/types';
import { usePollInterval } from './useLive';

/** Cache key of the active requests, shared by the shell, home and the queue. */
export const QUEUE_KEY = ['queue'] as const;

/** The active requests, asked for again every `interval` ms. */
export function useQueue(interval: number) {
  const refetchInterval = usePollInterval(interval);
  return useQuery({
    queryKey: QUEUE_KEY,
    queryFn: () => tmaGet<QueueList>('/queue'),
    refetchInterval,
  });
}
