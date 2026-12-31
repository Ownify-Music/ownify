import { useQuery, useQueryClient, type QueryState } from '@tanstack/react-query';
import { tmaGet } from '../api/client';

/** The server itself waits a few seconds before it answers "pending". */
const ATTEMPTS = 10;

/**
 * Reads something the server gathers in the background: asked for again while
 * it answers "pending"; `waiting` while more may come.
 */
export function usePendingQuery<T extends { state: string }>(
  queryKey: string[],
  path: string,
  pollMs: number,
  staleTime?: number,
): { data: T | undefined; waiting: boolean } {
  const client = useQueryClient();
  const unfinished = (state: QueryState<T> | undefined) =>
    state?.data?.state === 'pending' &&
    state.dataUpdateCount + state.errorUpdateCount < ATTEMPTS;
  const { data, isPending } = useQuery<T>({
    queryKey,
    queryFn: () => tmaGet<T>(path),
    staleTime,
    refetchInterval: ({ state }) => (unfinished(state) ? pollMs : false),
  });
  return {
    data,
    waiting: isPending || unfinished(client.getQueryState<T>(queryKey)),
  };
}
