import { useMutation, useQuery } from '@tanstack/react-query';
import { Trash2 } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { tmaGet, tmaPost } from '../../api/client';
import type { StorageView } from '../../api/types';
import Button from '../../components/Button';
import { MoreLink } from '../../components/Card';
import ConfirmDialog from '../../components/ConfirmDialog';
import ProgressBar from '../../components/ProgressBar';
import QueryError from '../../components/QueryError';
import { InfoRow, SettingsGroup } from '../../components/SettingRow';
import { Skeleton } from '../../components/Skeleton';
import { extensionStorageAreas } from '../../extensions';
import type { StorageAreaCaption } from '../../extensions/types';
import { useInvalidate } from '../../hooks/useInvalidate';
import { ME_KEY } from '../../hooks/useMe';
import { useSilentTracks } from '../../hooks/useSilence';
import { useFormat } from '../../i18n/format';
import { useErrorText } from '../../i18n/useErrorText';
import { useT } from '../../i18n/useT';
import { useToast } from '../../providers/ToastProvider';

const CORE_AREAS: Record<string, StorageAreaCaption> = {
  library: { label: 'storage-area-library' },
  import: { label: 'storage-area-import' },
  backups: { label: 'storage-area-backups' },
};
const KEY = ['storage'];

/** The disk of the library, what takes it, and the clean-up for the owner. */
export default function StorageGroup() {
  const t = useT();
  const storage = useQuery({
    queryKey: KEY,
    queryFn: () => tmaGet<StorageView>('/storage'),
    retry: false,
  });

  // a link of the bot and the tile on the home page lead here
  const [query] = useSearchParams();
  const asked = query.get('show') === 'storage';
  const place = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (asked) place.current?.scrollIntoView({ block: 'start' });
  }, [asked, storage.isPending]);

  return (
    <div ref={place} className="scroll-mt-4">
      <SettingsGroup title={t('storage-title')}>
        {storage.isPending ? (
          <Skeleton className="m-3.5 h-32" />
        ) : storage.isError ? (
          <QueryError query={storage} />
        ) : (
          <Rows storage={storage.data} />
        )}
      </SettingsGroup>
    </div>
  );
}

function Rows({ storage }: { storage: StorageView }) {
  const t = useT();
  const format = useFormat();
  const captions = { ...CORE_AREAS, ...extensionStorageAreas() };
  const { total_bytes: total, free_bytes: free, scan_interval_hours: hours } = storage;
  return (
    <>
      {total && free !== null ? (
        <div className="flex flex-col gap-2 p-3.5">
          <p className={`text-body font-[560] ${storage.low ? 'text-warn' : 'text-ink'}`}>
            {t('storage-free', { free: format.size(free), total: format.size(total) })}
          </p>
          <ProgressBar
            percent={(1 - free / total) * 100}
            label={t('storage-title')}
            tone={storage.low ? 'warn' : 'accent'}
          />
          {storage.low ? (
            <p className="text-caption text-muted">{t('disk-low-title')}</p>
          ) : null}
        </div>
      ) : null}
      {storage.areas.map(({ name, bytes, cleanable_bytes: cleanable }) => {
        const caption = captions[name];
        const hints = [
          caption?.hint && t(caption.hint),
          cleanable > 0 && t('storage-area-cleanable', { size: format.size(cleanable) }),
        ].filter(Boolean);
        return (
          <InfoRow
            key={name}
            label={caption ? t(caption.label) : name}
            description={hints.join('. ')}
          >
            <span className="text-small text-muted tabular-nums">{format.size(bytes)}</span>
          </InfoRow>
        );
      })}
      <InfoRow label={t('storage-scan')}>
        <span className="text-small text-muted">
          {hours > 0
            ? t('storage-scan-every', { hours: format.number(hours) })
            : t('storage-scan-manual')}
        </span>
      </InfoRow>
      <LongSilence />
      {storage.can_clean_up ? <CleanUp storage={storage} /> : null}
    </>
  );
}

/** Leads to the tracks with long silence, while there are any. */
function LongSilence() {
  const t = useT();
  const count = useSilentTracks().data?.items.length ?? 0;
  if (count === 0) return null;
  return (
    <InfoRow label={t('silence-page-title')}>
      <MoreLink to="/library/silence">{t('track-count', { count })}</MoreLink>
    </InfoRow>
  );
}

function CleanUp({ storage }: { storage: StorageView }) {
  const t = useT();
  const format = useFormat();
  const errorText = useErrorText();
  const toast = useToast();
  const invalidate = useInvalidate();
  const [open, setOpen] = useState(false);
  const cleanable = storage.areas.reduce((sum, area) => sum + area.cleanable_bytes, 0);
  const cleanUp = useMutation({
    mutationFn: () => tmaPost<{ freed_bytes: number }>('/storage/cleanup', {}),
    onSuccess: ({ freed_bytes: freed }) =>
      toast(t('storage-clean-done', { size: format.size(freed) })),
    onError: (error) => toast(errorText(error)),
    onSettled: () => {
      setOpen(false);
      invalidate([KEY, ME_KEY]);
    },
  });
  return (
    <div className="flex justify-end p-3.5">
      <Button
        size="sm"
        icon={Trash2}
        disabled={cleanable === 0}
        onClick={() => setOpen(true)}
      >
        {t('storage-clean-button')}
      </Button>
      <ConfirmDialog
        open={open}
        title={t('storage-clean-title')}
        confirm={t('storage-clean-button')}
        danger
        pending={cleanUp.isPending}
        onConfirm={() => cleanUp.mutate()}
        onClose={() => setOpen(false)}
      >
        <p className="text-small font-[560] text-ink">
          {t('storage-area-cleanable', { size: format.size(cleanable) })}
        </p>
        <p className="text-small text-muted">{t('storage-clean-hint')}</p>
      </ConfirmDialog>
    </div>
  );
}
