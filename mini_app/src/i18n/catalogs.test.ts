import { describe, expect, it } from 'vitest';
import { ApiError } from '../api/client';
import { ENGLISH, LANGUAGES, loadCatalog } from './catalogs';
import { createTranslate } from './translator';
import { errorText } from './useErrorText';

describe('collected catalogs', () => {
  it('load for every language of the list', async () => {
    for (const language of LANGUAGES) {
      const catalog = await loadCatalog(language.locale);
      expect(catalog.locale).toBe(language.locale);
      expect(catalog.direction).toBe(language.direction);
      expect(catalog.sources.length).toBeGreaterThanOrEqual(2);
    }
  });

  it('are English for a language Ownify does not have', async () => {
    expect(await loadCatalog('xx')).toBe(ENGLISH);
  });

  it('explain errors in Russian', async () => {
    const t = createTranslate(await loadCatalog('ru'), ENGLISH);

    const text = (code: string | null, params = {}, detail: string | null = 'Why') =>
      errorText(t, new ApiError(409, { code, params, detail }));

    expect(text('rate_limited', { seconds: 3 })).toBe(
      'Слишком много запросов: повторите через 3 секунды',
    );
    expect(text('already_running', { what: 'scan' })).toContain('Сканирование');
    // a code this version does not know, and an answer without a code
    expect(text('from_the_future')).toBe('Не получилось: Why');
    expect(text(null)).toBe('Why');
    expect(errorText(t, new ApiError(0, 'error-unreachable'))).toContain('не отвечает');
    expect(errorText(t, new TypeError('x'))).toBe('Что-то пошло не так. Попробуйте ещё раз.');
  });
});
