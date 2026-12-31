import { useQuery } from '@tanstack/react-query';
import { tmaGet } from '../api/client';
import type { TmaMe } from '../api/types';

/** Cache key of `GET /tma/me`. */
export const ME_KEY = ['tma', 'me'] as const;

/** The user, their language and the library summary. */
export function useMe() {
  return useQuery({
    queryKey: ME_KEY,
    queryFn: () => tmaGet<TmaMe>('/me'),
    retry: false,
  });
}
