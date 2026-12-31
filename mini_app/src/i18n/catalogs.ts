/**
 * The text catalogs, copied to `src/locales/` before `dev`, `build` and `test`
 * (`scripts/collect-extensions.mjs`): `core/<locale>/*.ftl` and
 * `<module>/<locale>/*.ftl`. English is part of the main bundle; every other
 * locale is a chunk of its own, loaded when it is first shown.
 */
import languages from '../locales/languages.json';
import { SOURCE_LOCALE, type Catalog, type Direction } from './translator';

export interface Language {
  locale: string;
  /** The language's name in the language itself. */
  name: string;
  direction: Direction;
  /** `false`: machine-translated, not read by a speaker yet. */
  reviewed: boolean;
}

export const LANGUAGES = languages as Language[];

const english = import.meta.glob<string>('../locales/*/en/*.ftl', {
  query: '?raw',
  import: 'default',
  eager: true,
});
const others = import.meta.glob<string>(
  ['../locales/*/*/*.ftl', '!../locales/*/en/*.ftl'],
  { query: '?raw', import: 'default' },
);

/** Paths in reading order: the core first, then the modules by name. */
function inOrder(paths: string[]): string[] {
  const isModule = (path: string) => (path.startsWith('../locales/core/') ? 0 : 1);
  return paths.sort((a, b) => isModule(a) - isModule(b) || (a < b ? -1 : 1));
}

export function isLanguage(locale: string): boolean {
  return LANGUAGES.some((language) => language.locale === locale);
}

function directionOf(locale: string): Direction {
  return LANGUAGES.find((language) => language.locale === locale)?.direction ?? 'ltr';
}

export const ENGLISH: Catalog = {
  locale: SOURCE_LOCALE,
  direction: 'ltr',
  sources: inOrder(Object.keys(english)).map((path) => english[path]),
};

/** The modules with texts in this build. */
export const MODULES: string[] = [
  ...new Set(Object.keys(english).map((path) => path.split('/')[2])),
]
  .filter((owner) => owner !== 'core')
  .sort();

/** The catalog of a locale; rejects when a chunk cannot be loaded. */
export async function loadCatalog(locale: string): Promise<Catalog> {
  if (locale === SOURCE_LOCALE || !isLanguage(locale)) return ENGLISH;
  const paths = inOrder(
    Object.keys(others).filter((path) => path.split('/')[3] === locale),
  );
  return {
    locale,
    direction: directionOf(locale),
    sources: await Promise.all(paths.map((path) => others[path]())),
  };
}
