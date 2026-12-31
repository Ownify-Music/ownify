import { createElement } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { createTranslate, type Catalog } from './translator';

const catalog = (locale: string, ...sources: string[]): Catalog => ({
  locale,
  direction: locale === 'ar' ? 'rtl' : 'ltr',
  sources,
});

const english = catalog(
  'en',
  `
hello = Hello, { $name }
only-english = Only here
files = { $count ->
    [one] { $count } file
   *[other] { $count } files
 }
linked = Read <link>the guide</link> first
`,
);

afterEach(() => vi.restoreAllMocks());

describe('texts', () => {
  it('follow the plural rules and digit grouping of the locale', () => {
    const t = createTranslate(
      catalog(
        'ru',
        `
files = { $count ->
    [one] { $count } файл
    [few] { $count } файла
   *[many] { $count } файлов
 }
`,
      ),
      english,
    );
    expect(t('files', { count: 1 })).toBe('1 файл');
    expect(t('files', { count: 3 })).toBe('3 файла');
    expect(t('files', { count: 11 })).toBe('11 файлов');
    expect(t('files', { count: 12345 })).toBe('12\u00a0345 файлов');
  });

  it('have no invisible marks in a left-to-right language', () => {
    const t = createTranslate(english, english);
    expect(t('hello', { name: 'Кино & <b>' })).toBe('Hello, Кино & <b>');
  });

  it('fall back to English and log it once', () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
    const t = createTranslate(catalog('de', 'hello = Hallo, { $nobody }'), english);

    expect(t('only-english')).toBe('Only here');
    expect(t('only-english')).toBe('Only here');
    expect(t('hello', { name: 'Ann' })).toBe('Hello, Ann');
    expect(t('no-such-id')).toBe('no-such-id');
    expect(warn.mock.calls.map(([line]) => String(line).split(':')[0])).toEqual([
      'missing text only-english [de]',
      'missing text hello [de]',
      'missing text no-such-id [de]',
      'missing text no-such-id [en]',
    ]);
  });

  it('isolate values in a right-to-left language, but not keys', () => {
    const t = createTranslate(
      catalog(
        'ar',
        `
hello = مرحبا { $name }
files = { $count } ملف
kind = { $value ->
    [plain_text] نص
   *[other] آخر
 }
`,
      ),
      english,
    );
    expect(t('hello', { name: 'OK Computer (Live)' })).toBe(
      'مرحبا \u2068OK Computer (Live)\u2069',
    );
    expect(t('kind', { value: 'plain_text' })).toBe('نص');
    expect(t('files', { count: 12 })).toBe('12 ملف');
  });

  it('do not let a later file redefine an id', () => {
    const error = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const doubled = catalog('en', 'title = Core', 'title = Module');

    expect(createTranslate(doubled, doubled)('title')).toBe('Core');
    expect(error).toHaveBeenCalled();
  });

  it('take elements', () => {
    const t = createTranslate(english, english);
    const nodes = t.rich('linked', { link: createElement('a', { href: '/guide' }) });

    expect(nodes[0]).toBe('Read ');
    expect(nodes[1]).toMatchObject({
      type: 'a',
      props: { href: '/guide', children: 'the guide' },
    });
    expect(nodes[2]).toBe(' first');
  });
});
