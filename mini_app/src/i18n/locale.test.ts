import { afterEach, describe, expect, it, vi } from 'vitest';
import { firstLocale, matchLocale, rememberLocale } from './locale';

const ALL = ['en', 'ru', 'pt-BR', 'zh-Hans'];

function stubStorage(): void {
  const values = new Map<string, string>();
  vi.stubGlobal('localStorage', {
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => values.set(key, value),
  });
}

afterEach(() => vi.unstubAllGlobals());

describe('matchLocale', () => {
  it.each([
    ['ru', 'ru'],
    ['RU_ru', 'ru'],
    ['pt', 'pt-BR'],
    ['pt-PT', 'pt-BR'],
    ['zh_TW', 'zh-Hans'],
    ['zh-hans', 'zh-Hans'],
    ['de', null],
    ['rus', null],
    ['', null],
    [null, null],
  ])('%s is %s', (tag, expected) => {
    expect(matchLocale(tag, ALL)).toBe(expected);
  });
});

describe('firstLocale', () => {
  it('follows the surroundings, or is English', () => {
    stubStorage();
    expect(firstLocale(['ru-RU'])).toBe('ru');
    expect(firstLocale(['sv', 'pt-PT', 'ru'])).toBe('pt-BR');
    expect(firstLocale([])).toBe('en');
  });

  it('prefers the language the server named last', () => {
    stubStorage();
    rememberLocale('en');
    expect(firstLocale(['ru'])).toBe('en');
  });

  it('works without a storage', () => {
    vi.stubGlobal('localStorage', undefined);
    rememberLocale('en');
    expect(firstLocale(['ru'])).toBe('ru');
  });
});
