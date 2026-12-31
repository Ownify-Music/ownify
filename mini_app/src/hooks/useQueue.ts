import { useQuery } from '@tanstack/react-query';
import { tmaGet } from '../api/client';
import type { QueueList } from '../api/types';

/** Cache key of the active requests, shared by the shell, home and the queue. */
export const QUEUE_KEY = ['queue'] as const;

/** The active requests, asked for again every `refetchInterval` ms. */
export function useQueue(refetchInterval: number) {
  return useQuery({
    queryKey: QUEUE_KEY,
    queryFn: () => tmaGet<QueueList>('/queue'),
    refetchInterval,
  });
}
