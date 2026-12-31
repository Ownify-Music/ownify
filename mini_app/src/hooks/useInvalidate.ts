import { useQueryClient, type QueryKey } from '@tanstack/react-query';
import { useCallback } from 'react';
import { ME_KEY } from './useMe';

/** What shows which albums, artists and genres the library has. */
export const LIBRARY_KEYS: QueryKey[] = [
  ['albums'],
  ['artists'],
  ['artist'],
  ['genres'],
  ['stats'],
  ['search-library'],
  ['weekly-album'],
  ME_KEY,
];

/**
 * Has these queries read again: now, and once more after each of the `later`
 * delays, for what the server itself learns only by and by.
 */
export function useInvalidate(): (keys: QueryKey[], later?: number[]) => void {
  const client = useQueryClient();
  return useCallback(
    (keys, later = []) => {
      const reread = () => {
        for (const queryKey of keys) void client.invalidateQueries({ queryKey });
      };
      reread();
      for (const delay of later) window.setTimeout(reread, delay);
    },
    [client],
  );
}
