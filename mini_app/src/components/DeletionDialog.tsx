import type { DeletionTargets } from '../api/types';
import { useDeletion, useDeletionPreview } from '../hooks/useDeletion';
import { useFormat } from '../i18n/format';
import { useErrorText } from '../i18n/useErrorText';
import { useT } from '../i18n/useT';
import ConfirmDialog from './ConfirmDialog';
import Notice from './Notice';
import { Skeleton } from './Skeleton';
import Slot from './Slot';

/** Asks before albums or songs leave the library, and deletes them. */
export default function DeletionDialog({
  targets,
  onClose,
  onDeleted,
}: {
  /** `null`: nothing is asked. */
  targets: DeletionTargets | null;
  onClose: () => void;
  onDeleted: () => void;
}) {
  const t = useT();
  const format = useFormat();
  const errorText = useErrorText();
  const preview = useDeletionPreview(targets);
  const deletion = useDeletion(() => {
    onClose();
    onDeleted();
  });
  const { data } = preview;
  const lines = data
    ? [
        t('deletion-tracks', { count: data.tracks }),
        data.free_bytes > 0 && t('deletion-frees', { size: format.size(data.free_bytes) }),
      ].filter(Boolean)
    : [];
  return (
    <ConfirmDialog
      open={targets !== null}
      title={t('deletion-title')}
      names={data?.items.map((item) =>
        [item.artist, item.title].filter(Boolean).join(' — '),
      )}
      confirm={t('delete-button')}
      danger
      disabled={!data || data.tracks === 0}
      pending={deletion.isPending}
      onConfirm={() => targets && deletion.mutate(targets)}
      onClose={onClose}
    >
      {data ? (
        <div className="flex flex-col gap-2 text-small text-muted">
          <p className="font-medium text-ink">{lines.join(' · ')}</p>
          {data.shared_bytes > 0 ? (
            <p>{t('deletion-shared', { size: format.size(data.shared_bytes) })}</p>
          ) : null}
          {data.unknown_tracks > 0 ? (
            <p>{t('deletion-unknown', { count: data.unknown_tracks })}</p>
          ) : null}
          <p>{t('deletion-final')}</p>
          <Slot name="deletion.note" preview={data} />
          {data.requested_by_others ? (
            <Notice tone="warn">{t('deletion-others')}</Notice>
          ) : null}
        </div>
      ) : preview.isError ? (
        <Notice tone="bad">{errorText(preview.error)}</Notice>
      ) : (
        <div className="flex flex-col gap-2">
          <Skeleton className="h-5 w-3/5" />
          <Skeleton className="h-4 w-2/5" />
          <Skeleton className="h-10" />
        </div>
      )}
    </ConfirmDialog>
  );
}
