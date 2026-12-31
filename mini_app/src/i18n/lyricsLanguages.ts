/** Languages the lyrics can be translated into, as a `PickerSheet` offers them. */
import type { EffectiveSettings } from '../api/types';
import type { PickerOption } from '../components/PickerSheet';
import { LANGUAGES } from './catalogs';
import { useFormat, type Format } from './format';
import { useI18n } from './I18nProvider';

/** The languages of the interface, by their ISO 639-1 codes. */
export const LYRICS_LANGUAGES =
  'en ru uk es de fr pt it tr pl ja zh ko ar hi id vi'.split(' ');

type LanguageSettings = Pick<EffectiveSettings, 'recent_languages'> & {
  values: Pick<EffectiveSettings['values'], 'target_language'>;
};

/**
 * The likely ones first, as in the bot: the user's own, those asked for
 * lately, the language of the interface; then the rest by name.
 */
export function lyricsLanguageOptions(
  settings: LanguageSettings | undefined,
  format: Pick<Format, 'languageName'>,
  locale: string,
): PickerOption[] {
  const likely = [
    settings?.values.target_language,
    ...(settings?.recent_languages ?? []),
    locale.split('-')[0],
  ].filter((code): code is string => Boolean(code));
  const rest = [...LYRICS_LANGUAGES].sort((a, b) =>
    format.languageName(a).localeCompare(format.languageName(b), locale),
  );
  return [...new Set([...likely, ...rest])].map((code) => ({
    value: code,
    label: format.languageName(code),
    // found by the name in the language itself as well
    keywords: LANGUAGES.find((language) => language.locale.split('-')[0] === code)?.name,
  }));
}

/** The options in the language of the interface. */
export function useLyricsLanguages(settings: LanguageSettings | undefined): PickerOption[] {
  const { locale } = useI18n();
  return lyricsLanguageOptions(settings, useFormat(), locale);
}
