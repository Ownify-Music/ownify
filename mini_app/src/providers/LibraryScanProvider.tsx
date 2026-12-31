import { useMutation, useQuery } from '@tanstack/react-query';
import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { ApiError, tmaGet, tmaPost } from '../api/client';
import type { LibraryScanStatus } from '../api/types';
import { LIBRARY_KEYS, useInvalidate } from '../hooks/useInvalidate';
import { LibraryScanContext, scanResultText } from '../hooks/useLibraryScan';
import { useErrorText } from '../i18n/useErrorText';
import { useT } from '../i18n/useT';
import { useToast } from './ToastProvider';

const SCAN_KEY = ['library-scan'] as const;
const POLL_MS = 2000;

/**
 * Follows a scan of the library started here to its end, whatever page is
 * open by then: its result is told in a toast and the library is read again;
 * the bot stays silent about it.
 */
export function LibraryScanProvider({ children }: { children: ReactNode }) {
  const t = useT();
  const toast = useToast();
  const errorText = useErrorText();
  const invalidate = useInvalidate();
  const [startedAt, setStartedAt] = useState<number | null>(null);
  const watching = startedAt !== null;

  const status = useQuery({
    queryKey: SCAN_KEY,
    queryFn: () => tmaGet<LibraryScanStatus>('/library/scan'),
    enabled: watching,
    refetchInterval: watching ? POLL_MS : false,
  });
  const { mutate, isPending } = useMutation({
    mutationFn: () => tmaPost<{ started: boolean }>('/library/scan', {}),
    onSuccess: () => setStartedAt(Date.now()),
    onError: (error) => {
      // the user's own scan runs already: wait for its result
      if (error instanceof ApiError && error.status === 409) setStartedAt(Date.now());
      else toast(errorText(error));
    },
  });

  // an answer from before this scan started says nothing about it
  const { data, dataUpdatedAt } = status;
  const finished =
    startedAt !== null && dataUpdatedAt > startedAt && data && !data.running;
  useEffect(() => {
    if (!finished) return;
    setStartedAt(null);
    if (data.last) toast(scanResultText(t, data.last));
    invalidate(LIBRARY_KEYS);
  }, [finished, data, t, toast, invalidate]);

  const running = isPending || watching;
  const scan = useMemo(() => ({ running, start: () => mutate() }), [running, mutate]);
  return (
    <LibraryScanContext.Provider value={scan}>{children}</LibraryScanContext.Provider>
  );
}
