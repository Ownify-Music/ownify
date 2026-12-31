import { useEffect } from 'react';
import { applyTheme } from '../providers/theme';
import { useSettings } from './useUserSettings';

/**
 * Keep the page in the user's theme: applied once the settings arrive (until
 * then the one of the last visit shows) and again whenever they change.
 */
export function useAppliedTheme(): void {
  const { data } = useSettings();
  const theme = data?.values.theme;
  useEffect(() => {
    if (theme) {
      applyTheme(theme);
    }
  }, [theme]);
}
