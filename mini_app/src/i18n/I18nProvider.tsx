import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import Spinner from '../components/Spinner';
import { ENGLISH, loadCatalog } from './catalogs';
import { createTranslate, SOURCE_LOCALE, type Catalog, type Translate } from './translator';

export interface I18n {
  /** The locale the texts are in; English while the chosen one cannot load. */
  locale: string;
  t: Translate;
}

const I18nContext = createContext<I18n>({
  locale: SOURCE_LOCALE,
  t: createTranslate(ENGLISH, ENGLISH),
});

export function useI18n(): I18n {
  return useContext(I18nContext);
}

/** A chunk that fails to load is tried once more; then the texts are English. */
async function loadOrEnglish(locale: string): Promise<Catalog> {
  try {
    return await loadCatalog(locale).catch(() => loadCatalog(locale));
  } catch (error) {
    console.warn(`texts [${locale}] could not be loaded`, error);
    return ENGLISH;
  }
}

/**
 * Texts in `locale` for everything below. Until the first catalog is loaded a
 * spinner shows; on a later change the old texts stay until the new ones are
 * there.
 */
export function I18nProvider({
  locale = SOURCE_LOCALE,
  children,
}: {
  locale?: string;
  children: ReactNode;
}) {
  const [catalog, setCatalog] = useState<Catalog | null>(
    locale === SOURCE_LOCALE ? ENGLISH : null,
  );

  useEffect(() => {
    let current = true;
    void loadOrEnglish(locale).then((loaded) => {
      if (current) setCatalog(loaded);
    });
    return () => {
      current = false;
    };
  }, [locale]);

  useEffect(() => {
    if (catalog) {
      document.documentElement.lang = catalog.locale;
      document.documentElement.dir = catalog.direction;
    }
  }, [catalog]);

  const value = useMemo<I18n | null>(
    () => catalog && { locale: catalog.locale, t: createTranslate(catalog, ENGLISH) },
    [catalog],
  );
  if (!value) return <Spinner />;
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}
