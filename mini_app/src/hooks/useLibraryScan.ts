import { createContext, useContext } from 'react';
import type { LibraryScanResult } from '../api/types';
import type { Translate } from '../i18n/translator';

/** The result of a finished scan in a sentence or two. */
export function scanResultText(t: Translate, result: LibraryScanResult): string {
  return [
    result.registered > 0
      ? t('library-scan-added', { count: result.registered })
      : t('library-scan-nothing-new'),
    result.settling > 0 ? t('library-scan-settling', { count: result.settling }) : '',
  ]
    .filter(Boolean)
    .join(' ');
}

export interface LibraryScan {
  running: boolean;
  start: () => void;
}

export const LibraryScanContext = createContext<LibraryScan>({
  running: false,
  start: () => undefined,
});

/** Looks for new folders in the library (`LibraryScanProvider`). */
export function useLibraryScan(): LibraryScan {
  return useContext(LibraryScanContext);
}
