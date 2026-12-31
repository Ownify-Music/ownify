import { useMutation, useQuery } from '@tanstack/react-query';
import { tmaPost } from '../api/client';
import type { DeletionPreview, DeletionResult, DeletionTargets } from '../api/types';
import { useFormat } from '../i18n/format';
import { useErrorText } from '../i18n/useErrorText';
import { useT } from '../i18n/useT';
import { useToast } from '../providers/ToastProvider';
import { LIBRARY_KEYS, useInvalidate } from './useInvalidate';

/** Navidrome scans after a deletion: the library is read again meanwhile. */
const REREAD_AFTER_MS = [3000, 10_000];
/** So long an answer from before the scan does not bring them back. */
const HIDDEN_MS = 30_000;

const deleted = new Map<string, number>();

/** Whether an album or a song was deleted here a moment ago. */
export function wasDeleted(id: string): boolean {
  const at = deleted.get(id);
  return at !== undefined && Date.now() - at < HIDDEN_MS;
}

/** What a deletion would do; asked while the question is open. */
export function useDeletionPreview(targets: DeletionTargets | null) {
  return useQuery({
    queryKey: ['deletion', targets],
    queryFn: () => tmaPost<DeletionPreview>('/library/delete/preview', targets),
    enabled: targets !== null,
    staleTime: 0,
    gcTime: 0,
    retry: false,
  });
}

/** Deletes; a toast tells what went. */
export function useDeletion(onDeleted: () => void) {
  const t = useT();
  const format = useFormat();
  const toast = useToast();
  const errorText = useErrorText();
  const invalidate = useInvalidate();

  return useMutation({
    mutationFn: (targets: DeletionTargets) =>
      tmaPost<DeletionResult>('/library/delete', targets),
    onSuccess: (result, targets) => {
      const failed = result.failed.length;
      if (failed === 0) {
        for (const id of [...targets.albums, ...targets.songs]) deleted.set(id, Date.now());
      }
      toast(
        [
          t('deletion-done', {
            count: result.tracks - failed,
            size: format.size(result.free_bytes),
          }),
          failed > 0 && t('deletion-failed', { titles: result.failed.join(', ') }),
        ]
          .filter(Boolean)
          .join('. '),
      );
      onDeleted();
      invalidate(
        [...LIBRARY_KEYS, ['album'], ['track'], ['request'], ['history']],
        REREAD_AFTER_MS,
      );
    },
    onError: (error) => toast(errorText(error)),
  });
}
