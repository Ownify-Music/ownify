import { useEffect, useState, type ReactNode } from 'react';
import { useMe } from '../hooks/useMe';
import { I18nProvider } from '../i18n/I18nProvider';
import { firstLocale, rememberLocale } from '../i18n/locale';
import { useTelegramContext } from './TelegramProvider';

/**
 * Texts in the user's language: a first guess at once, then the language the
 * server answers.
 */
export function LocaleProvider({ children }: { children: ReactNode }) {
  const { languageCode } = useTelegramContext();
  const [first] = useState(() => firstLocale(languageCode));
  const named = useMe().data?.locale;

  useEffect(() => {
    if (named) rememberLocale(named);
  }, [named]);

  return <I18nProvider locale={named ?? first}>{children}</I18nProvider>;
}
