import { useI18n } from './I18nProvider';
import type { Translate } from './translator';

/**
 * The texts of the user's language: `const t = useT(); t('not-found-title')`.
 * Read them while rendering, never at import time.
 */
export function useT(): Translate {
  return useI18n().t;
}
