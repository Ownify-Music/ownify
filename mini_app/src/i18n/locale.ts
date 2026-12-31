/**
 * The language of the first screen. The server knows the user's language
 * (`GET /tma/me`); until it answers, the last one it named is shown, or the
 * one of Telegram or of the browser.
 */
import { LANGUAGES } from './catalogs';
import { SOURCE_LOCALE } from './translator';

const STORAGE_KEY = 'ownify_locale';

const languageOf = (tag: string) => tag.split('-')[0];

/**
 * The locale for a language tag (`pt-PT` → `pt-BR`), or `null`: the exact one
 * first, then one of the same language.
 */
export function matchLocale(
  tag: string | null | undefined,
  locales: string[] = LANGUAGES.map((language) => language.locale),
): string | null {
  const wanted = (tag ?? '').trim().replaceAll('_', '-').toLowerCase();
  if (!wanted) return null;
  return (
    locales.find((locale) => locale.toLowerCase() === wanted) ??
    locales.find((locale) => languageOf(locale.toLowerCase()) === languageOf(wanted)) ??
    null
  );
}

export function rememberLocale(locale: string): void {
  try {
    localStorage.setItem(STORAGE_KEY, locale);
  } catch {
    // storage unavailable: the next start begins with that of the surroundings
  }
}

function rememberedLocale(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

/** `languages`: what the surroundings ask for, the most wanted first. */
export function firstLocale(languages: readonly string[]): string {
  for (const tag of [rememberedLocale(), ...languages]) {
    const locale = matchLocale(tag);
    if (locale) return locale;
  }
  return SOURCE_LOCALE;
}
