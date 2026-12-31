import { describe, expect, it } from 'vitest';
import { scanResultText } from '../hooks/useLibraryScan';
import { createFormat } from '../i18n/format';
import { lyricsLanguageOptions } from '../i18n/lyricsLanguages';
import type { Translate } from '../i18n/translator';
import { lyricsCaption } from './lyricsState';

const t = ((id: string, args?: { count?: number }) =>
  args?.count === undefined ? id : `${id}:${args.count}`) as Translate;

describe('the caption of lyrics', () => {
  it('says synced and the language only where there are lyrics', () => {
    const lyrics = { synced: true, language: 'ja' };
    expect(lyricsCaption(t, { ...lyrics, status: 'translated' })).toBe(
      'lyrics-chip-translated · lyrics-synced · JA',
    );
    expect(lyricsCaption(t, { ...lyrics, status: 'not_found' })).toBe(
      'lyrics-chip-not_found',
    );
    expect(lyricsCaption(t, { ...lyrics, status: 'new_one' })).toBe('new_one');
  });
});

describe('the languages of lyrics', () => {
  it('begin with the likely ones and name each once', () => {
    const settings = { recent_languages: ['de', 'eo'], values: { target_language: 'fr' } };
    const values = lyricsLanguageOptions(settings, createFormat('en'), 'pt-BR').map(
      (option) => option.value,
    );
    expect(values.slice(0, 5)).toEqual(['fr', 'de', 'eo', 'pt', 'ar']);
    expect(new Set(values).size).toBe(values.length);
  });
});

describe('the result of a scan', () => {
  it('tells what is new and what still copies', () => {
    const result = { registered: 2, settling: 1, albums: [], finished_at: 0 };
    expect(scanResultText(t, result as never)).toBe(
      'library-scan-added:2 library-scan-settling:1',
    );
    expect(scanResultText(t, { ...result, registered: 0, settling: 0 } as never)).toBe(
      'library-scan-nothing-new',
    );
  });
});
