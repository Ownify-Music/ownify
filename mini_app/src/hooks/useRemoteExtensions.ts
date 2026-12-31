import { useQuery, useQueryClient } from '@tanstack/react-query';
import { tmaGet, tmaPatch } from '../api/client';
import type { RemoteExtension, RemoteValue } from '../api/types';
import { useSave } from './useSave';

const REMOTE_KEY = ['remote-extensions'] as const;

interface RemoteExtensions {
  items: RemoteExtension[];
}

/**
 * The containers that answer, with their settings and actions. They add to a
 * page: without an answer it is shown without them.
 */
export function useRemoteExtensions(): RemoteExtension[] {
  const query = useQuery({
    queryKey: REMOTE_KEY,
    queryFn: () => tmaGet<RemoteExtensions>('/remote-extensions'),
    staleTime: 60_000,
  });
  return query.data?.items ?? [];
}

/** Saves settings of a container; `null` restores the default. */
export function useSaveRemoteSettings(
  name: string,
): (values: Record<string, RemoteValue | null>) => Promise<boolean> {
  const queryClient = useQueryClient();
  return useSave(
    (values: Record<string, RemoteValue | null>) =>
      tmaPatch<RemoteExtension>(
        `/remote-extensions/${encodeURIComponent(name)}/settings`,
        { values },
      ),
    (saved) =>
      queryClient.setQueryData<RemoteExtensions>(
        REMOTE_KEY,
        (known) =>
          known && {
            items: known.items.map((item) => (item.name === name ? saved : item)),
          },
      ),
  );
}
