import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef } from 'react';
import { tmaGet, tmaPost } from '../api/client';
import type { ExtensionJob, RemoteTarget } from '../api/types';
import { usePollInterval } from './useLive';

const POLL_MS = 2_000;
// how long a page finds its job again without asking the server
const REMEMBERED_MS = 15 * 60_000;

interface JobOptions<D> {
  target?: RemoteTarget;
  /** Begin with this job instead of the one started here. */
  jobId?: string | null;
  /** Begin with the user's latest job of the action. */
  latest?: boolean;
  /** Called once when a job that ran on this page ends. */
  onEnd?: (job: ExtensionJob<D>) => void;
}

const jobsPath = (extension: string) =>
  `/remote-extensions/${encodeURIComponent(extension)}`;

/**
 * An action of a module's container: `start` it, and `job` follows it to its
 * end, asked for every two seconds while the page is seen, or
 * when the server tells of it. A return to the page
 * finds the job again.
 */
export function useExtensionJob<D = unknown>(
  extension: string,
  action: string,
  { target, jobId, latest = false, onEnd }: JobOptions<D> = {},
) {
  const queryClient = useQueryClient();
  const interval = usePollInterval(POLL_MS);
  const about = jobId ?? (target ? `${target.kind}:${target.id}` : null);
  const key = ['extension-job', extension, action, about];

  // the job whose end this page waits for
  const running = useRef<string | null>(null);

  const query = useQuery({
    queryKey: key,
    queryFn: async (): Promise<ExtensionJob<D> | null> => {
      const known = queryClient.getQueryData<ExtensionJob<D> | null>(key)?.id ?? jobId;
      if (known) return tmaGet(`/extension-jobs/${encodeURIComponent(known)}`);
      if (!latest) return null;
      const found = await tmaGet<{ items: ExtensionJob<D>[] }>(
        `${jobsPath(extension)}/jobs?action=${encodeURIComponent(action)}&limit=1`,
      );
      return found.items[0] ?? null;
    },
    // nothing to ask for before the first start
    enabled: (current) => latest || Boolean(jobId) || Boolean(current.state.data),
    staleTime: (current) =>
      current.state.data && current.state.data.state !== 'running' ? Infinity : 0,
    gcTime: REMEMBERED_MS,
    refetchInterval: (current) =>
      current.state.data?.state === 'running' ? interval : false,
  });

  const start = useMutation({
    mutationFn: (params: Record<string, unknown> = {}) =>
      tmaPost<ExtensionJob<D>>(
        `${jobsPath(extension)}/actions/${encodeURIComponent(action)}`,
        { target: target ?? null, params },
      ),
    onSuccess: async (job) => {
      // an answer about the job before would replace the new one
      await queryClient.cancelQueries({ queryKey: key });
      running.current = job.id;
      queryClient.setQueryData(key, job);
    },
  });

  const job = query.data ?? null;
  const ended = useRef(onEnd);
  ended.current = onEnd;
  useEffect(() => {
    if (!job) return;
    if (job.state === 'running') {
      running.current = job.id;
    } else if (running.current === job.id) {
      running.current = null;
      ended.current?.(job);
    }
  }, [job]);

  return {
    job,
    /** The first answer about the job is awaited. */
    isPending: query.isLoading,
    error: start.error ?? query.error,
    isRunning: start.isPending || job?.state === 'running',
    start: start.mutate,
    refetch: query.refetch,
  };
}
