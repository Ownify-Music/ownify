import { FluentBundle, FluentResource, type FluentVariable } from '@fluent/bundle';
import { cloneElement, type ReactElement, type ReactNode } from 'react';

export type TextArgs = Record<string, FluentVariable>;
export type Direction = 'ltr' | 'rtl';

/** `t(id, args)` renders a text; `t.rich` puts elements into its `<name>…</name>` parts. */
export interface Translate {
  (id: string, args?: TextArgs): string;
  rich: (
    id: string,
    elements: Record<string, ReactElement>,
    args?: TextArgs,
  ) => ReactNode[];
  /** Whether there is such a text (English has all of them). */
  has: (id: string) => boolean;
}

export interface Catalog {
  locale: string;
  direction: Direction;
  /** `.ftl` sources: the core's files first, then the modules'. */
  sources: string[];
}

export const SOURCE_LOCALE = 'en';

// first-strong isolate … pop directional isolate
const FSI = '\u2068';
const PDI = '\u2069';
const ONE_ASCII_WORD = /^\w*$/;
const ELEMENT = /<([a-z]+)>(.*?)<\/\1>/gs;

/** The tag `Intl` formats with: Arabic keeps Latin digits, like durations and formats. */
export function intlLocale(locale: string): string {
  return locale === 'ar' ? 'ar-u-nu-latn' : locale;
}

const reported = new Set<string>();

function report(id: string, locale: string, reason = ''): void {
  const key = `${id} [${locale}]`;
  if (!reported.has(key)) {
    reported.add(key);
    console.warn(`missing text ${key}${reason && `: ${reason}`}`);
  }
}

function buildBundle(catalog: Catalog): FluentBundle {
  const bundle = new FluentBundle(intlLocale(catalog.locale), {
    // the library would put invisible marks into every text, also around ids
    // users copy; `isolate` adds them where they matter
    useIsolating: false,
  });
  for (const source of catalog.sources) {
    // an id that exists already is refused: a module cannot redefine a text
    for (const error of bundle.addResource(new FluentResource(source))) {
      console.error(`text catalog [${catalog.locale}]: ${error.message}`);
    }
  }
  return bundle;
}

/**
 * In a right-to-left sentence a value gets marks around it, so its own
 * direction does not reorder the words. One Latin word needs none, and must
 * stay clean: it may be a key the message selects a variant by.
 */
function isolate(args: TextArgs): TextArgs {
  return Object.fromEntries(
    Object.entries(args).map(([name, value]) => [
      name,
      typeof value === 'string' && !ONE_ASCII_WORD.test(value)
        ? `${FSI}${value}${PDI}`
        : value,
    ]),
  );
}

function render(
  bundle: FluentBundle,
  locale: string,
  id: string,
  args: TextArgs,
): { text: string | null; clean: boolean } {
  const pattern = bundle.getMessage(id)?.value;
  if (!pattern) {
    report(id, locale);
    return { text: null, clean: false };
  }
  const errors: Error[] = [];
  const text = bundle.formatPattern(pattern, args, errors);
  if (errors.length > 0) {
    report(id, locale, errors.map((error) => error.message).join('; '));
  }
  return { text, clean: errors.length === 0 };
}

function withElements(
  text: string,
  elements: Record<string, ReactElement>,
): ReactNode[] {
  const nodes: ReactNode[] = [];
  let end = 0;
  for (const match of text.matchAll(ELEMENT)) {
    const element = elements[match[1]];
    if (!element) continue;
    if (match.index > end) nodes.push(text.slice(end, match.index));
    nodes.push(cloneElement(element, { key: match.index }, match[2]));
    end = match.index + match[0].length;
  }
  if (end < text.length) nodes.push(text.slice(end));
  return nodes;
}

/**
 * Texts of `catalog`. A message it lacks, or that fails to render, comes from
 * `english` and is logged once; an id unknown to both shows as the id.
 */
export function createTranslate(catalog: Catalog, english: Catalog): Translate {
  const own = buildBundle(catalog);
  const source = catalog.locale === english.locale ? own : buildBundle(english);

  const translate = (id: string, args: TextArgs = {}): string => {
    const first = render(
      own,
      catalog.locale,
      id,
      catalog.direction === 'rtl' ? isolate(args) : args,
    );
    if (first.clean || own === source) return first.text ?? id;
    return render(source, english.locale, id, args).text ?? id;
  };
  return Object.assign(translate, {
    rich: (id: string, elements: Record<string, ReactElement>, args?: TextArgs) =>
      withElements(translate(id, args), elements),
    has: (id: string) => source.hasMessage(id),
  });
}
