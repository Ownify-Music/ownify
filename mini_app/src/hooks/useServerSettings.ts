import { useQuery, useQueryClient } from '@tanstack/react-query';
import { tmaGet, tmaPatch } from '../api/client';
import type { EffectiveSettings, ServerSettingsValues, SettingsPatch } from '../api/types';
import { useSave } from './useSave';
import { SETTINGS_KEY } from './useUserSettings';

const SERVER_SETTINGS_KEY = ['server-settings'] as const;

type Answer<V> = Pick<EffectiveSettings<V>, 'values' | 'defaults' | 'customized'>;

/** The answer as a `SettingRow` reads settings: nothing here is ever locked. */
function asSettings<V>(answer: Answer<V>): EffectiveSettings<V> {
  return { ...answer, locked: {}, recent_languages: [] };
}

/**
 * The settings of the server, which only administrators may read. An extension
 * names its own in `V`.
 */
export function useServerSettings<V = ServerSettingsValues>() {
  return useQuery({
    queryKey: SERVER_SETTINGS_KEY,
    queryFn: () => tmaGet<Answer<V>>('/server-settings'),
    select: asSettings<V>,
  });
}

/** Changes settings of the server; `null` restores the value of `.env`. */
export function useSaveServerSettings<V = ServerSettingsValues>(): (
  patch: SettingsPatch<V>,
) => Promise<boolean> {
  const queryClient = useQueryClient();
  return useSave(
    (changes: SettingsPatch<V>) => tmaPatch<Answer<V>>('/server-settings', { changes }),
    (answer) => {
      queryClient.setQueryData(SERVER_SETTINGS_KEY, answer);
      // the defaults of everybody's own settings are among them
      void queryClient.invalidateQueries({ queryKey: SETTINGS_KEY });
    },
  );
}
