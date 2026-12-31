import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { tmaGet, tmaPost } from '../api/client';
import type { CheckView, ChecksView } from '../api/types';
import { useProblemText } from '../i18n/problems';
import { useErrorText } from '../i18n/useErrorText';
import { useT } from '../i18n/useT';
import { useToast } from '../providers/ToastProvider';

const CHECKS_KEY = ['checks'] as const;

/** What works on the server; only administrators may ask. */
export function useChecks(enabled = true) {
  return useQuery({
    queryKey: CHECKS_KEY,
    queryFn: () => tmaGet<ChecksView>('/checks'),
    staleTime: 60_000,
    retry: false,
    enabled,
  });
}

/** Looks again now instead of reading the last answers. */
export function useCheckAgain() {
  const client = useQueryClient();
  const toast = useToast();
  const errorText = useErrorText();
  return useMutation({
    mutationFn: () => tmaPost<ChecksView>('/checks', {}),
    onSuccess: (answer) => client.setQueryData(CHECKS_KEY, answer),
    onError: (error) => toast(errorText(error)),
  });
}

/** The name of a check and what is to be said about it; empty when it is fine. */
export function useCheckText(): (check: CheckView) => { name: string; state: string } {
  const t = useT();
  const problemText = useProblemText();
  return (check) => {
    const id = check.extension
      ? `${check.extension}-check-${check.name}`
      : `check-${check.name}`;
    return {
      name: check.label ?? (t.has(id) ? t(id) : check.name),
      state:
        check.state === 'ok'
          ? ''
          : check.state === 'off'
            ? t('checks-off')
            : problemText(check),
    };
  };
}

export function hasProblem({ state }: CheckView): boolean {
  return state === 'failed' || state === 'warning';
}
