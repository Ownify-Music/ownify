import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef } from 'react';
import { tmaDelete, tmaGet, tmaPost } from '../../api/client';
import type { InboxLeftFile, InboxStatus } from '../../api/types';
import { openExternal } from '../../surroundings/openExternal';
import { LIBRARY_KEYS, useInvalidate } from '../../hooks/useInvalidate';
import { useErrorText } from '../../i18n/useErrorText';
import { useToast } from '../../providers/ToastProvider';

const KEY = ['inbox'] as const;
const POLL_MS = 1000;

/** What to do with a file whose song the library has another file of. */
export type Decision = 'skip' | 'replace' | 'keep_both';
export type Decisions = Record<string, Decision>;

export interface ImportOptions {
  dry_run: boolean;
  strategy: InboxStatus['strategy'];
  translate: boolean;
  choices: Decisions;
}

/** The import of own files: the one that runs, else the latest. */
export function useInbox() {
  const invalidate = useInvalidate();
  const inbox = useQuery({
    queryKey: KEY,
    queryFn: () => tmaGet<InboxStatus>('/library/import'),
    retry: false,
    refetchInterval: (query) => (query.state.data?.running ? POLL_MS : false),
  });
  const running = inbox.data?.running ?? false;
  const before = useRef(running);
  useEffect(() => {
    if (before.current && !running) invalidate([...LIBRARY_KEYS, ['storage']]);
    before.current = running;
  }, [running, invalidate]);
  return inbox;
}

function useInboxCall<V>(call: (value: V) => Promise<InboxStatus>) {
  const client = useQueryClient();
  const toast = useToast();
  const errorText = useErrorText();
  return useMutation({
    mutationFn: call,
    onSuccess: (status) => client.setQueryData(KEY, status),
    onError: (error) => {
      toast(errorText(error));
      // somebody else may have started one
      void client.invalidateQueries({ queryKey: KEY });
    },
  });
}

export function useStartInbox() {
  return useInboxCall((options: ImportOptions) =>
    tmaPost<InboxStatus>('/library/import', options),
  );
}

export function useStopInbox() {
  return useInboxCall((_: void) => tmaDelete<InboxStatus>('/library/import'));
}

/** Opens the file manager in the browser, by a link that works once. */
export function useOpenFiles() {
  const toast = useToast();
  const errorText = useErrorText();
  return useMutation({
    mutationFn: () => tmaPost<{ path: string }>('/files/ticket', {}),
    onSuccess: ({ path }) => openExternal(new URL(path, window.location.origin).href),
    onError: (error) => toast(errorText(error)),
  });
}

/** The decisions that change something, about files that still wait for one. */
export function validDecisions(decisions: Decisions, left: InboxLeftFile[]): Decisions {
  const open = new Set(
    left.filter((file) => file.outcome === 'conflict').map((file) => file.path),
  );
  return Object.fromEntries(
    Object.entries(decisions).filter(
      ([path, decision]) => decision !== 'skip' && open.has(path),
    ),
  );
}
