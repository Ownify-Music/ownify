import { useQuery, useQueryClient } from '@tanstack/react-query';
import { tmaGet, tmaPatch } from '../api/client';
import type {
  EffectiveSettings,
  SettingsPatch,
  SettingsValues,
  TmaMe,
} from '../api/types';
import { ME_KEY } from './useMe';
import { useSave } from './useSave';

/** Cache key of the user's settings, shared by every reader and the editor. */
export const SETTINGS_KEY = ['settings'] as const;

/**
 * The user's effective settings — read by several features (app-wide data).
 * An extension names its own settings in `V` (the core's plus its keys).
 */
export function useSettings<V = SettingsValues>() {
  return useQuery({
    queryKey: SETTINGS_KEY,
    queryFn: () => tmaGet<EffectiveSettings<V>>('/settings'),
    staleTime: 60_000,
  });
}

/**
 * Saves one or more settings; the answer replaces the cached settings, and its
 * interface language is shown at once. A refusal is told in a toast. An
 * extension names its settings in `V`, as in `useSettings`.
 */
export function useSaveSettings<V = SettingsValues>(): (
  patch: SettingsPatch<V>,
) => Promise<boolean> {
  const queryClient = useQueryClient();
  return useSave(
    (patch: SettingsPatch<V>) => tmaPatch<EffectiveSettings<V>>('/settings', patch),
    (settings) => {
      queryClient.setQueryData(SETTINGS_KEY, settings);
      const { interface_language: locale } = settings.values as Partial<SettingsValues>;
      if (locale) {
        queryClient.setQueryData<TmaMe>(ME_KEY, (me) => me && { ...me, locale });
      }
    },
  );
}
