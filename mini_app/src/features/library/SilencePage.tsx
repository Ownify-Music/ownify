import { Scissors } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import type { SilentTrack } from '../../api/types';
import Button from '../../components/Button';
import { ListCard } from '../../components/ListRow';
import ConfirmDialog from '../../components/ConfirmDialog';
import EmptyState from '../../components/EmptyState';
import Page from '../../components/Page';
import ProgressBar from '../../components/ProgressBar';
import QueryError from '../../components/QueryError';
import { RowsSkeleton } from '../../components/Skeleton';
import {
  trimSilence,
  useLeaveSilence,
  useSilenceTexts,
  useSilentTracks,
  useTrimRefresh,
} from '../../hooks/useSilence';
import { useErrorText } from '../../i18n/useErrorText';
import { useT } from '../../i18n/useT';
import { useToast } from '../../providers/ToastProvider';

/** Every track with long silence at an end: trim it or leave it. */
export default function SilencePage() {
  const t = useT();
  const tracks = useSilentTracks();
  return (
    <Page title={t('silence-page-title')} width="text">
      {tracks.isPending ? (
        <RowsSkeleton rows={4} />
      ) : tracks.isError ? (
        <QueryError query={tracks} />
      ) : tracks.data.items.length === 0 ? (
        <EmptyState icon={Scissors} title={t('silence-none')} />
      ) : (
        <Tracks items={tracks.data.items} />
      )}
    </Page>
  );
}

/** One track after another; the server cuts one at a time anyway. */
function useTrimming() {
  const t = useT();
  const toast = useToast();
  const errorText = useErrorText();
  const refresh = useTrimRefresh();
  const [current, setCurrent] = useState<number | null>(null);
  const [progress, setProgress] = useState<number | null>(null);
  const here = useRef(true);
  useEffect(() => {
    here.current = true;
    return () => {
      here.current = false;
    };
  }, []);

  const run = async (ids: number[]) => {
    const failures: unknown[] = [];
    let count = 0;
    for (const [index, id] of ids.entries()) {
      // whoever leaves the page stops it after the current track
      if (!here.current) break;
      setCurrent(id);
      if (ids.length > 1) setProgress((index / ids.length) * 100);
      try {
        await trimSilence(id);
        count += 1;
      } catch (error) {
        failures.push(error);
      }
    }
    setCurrent(null);
    setProgress(null);
    refresh();
    toast(
      failures.length > 0 && ids.length === 1
        ? errorText(failures[0])
        : [
            t('silence-all-done', { count }),
            failures.length > 0 && t('silence-all-failed', { count: failures.length }),
          ]
            .filter(Boolean)
            .join('. '),
    );
  };
  return { current, progress, run };
}

function Tracks({ items }: { items: SilentTrack[] }) {
  const t = useT();
  const toast = useToast();
  const errorText = useErrorText();
  const leave = useLeaveSilence((error) => toast(errorText(error)));
  const { current, progress, run } = useTrimming();
  const [asking, setAsking] = useState(false);
  const busy = current !== null || leave.isPending;
  return (
    <>
      <p className="text-small text-muted">{t('silence-page-hint')}</p>
      {progress !== null ? (
        <ProgressBar percent={progress} label={t('silence-page-title')} />
      ) : items.length > 1 ? (
        <Button
          icon={Scissors}
          disabled={busy}
          className="self-start"
          onClick={() => setAsking(true)}
        >
          {t('silence-trim-all-button')}
        </Button>
      ) : null}
      <ListCard>
        {items.map((track) => (
          <Row
            key={track.track_id}
            track={track}
            busy={busy}
            trimming={current === track.track_id}
            onTrim={() => void run([track.track_id])}
            onLeave={() => leave.mutate(track.track_id)}
          />
        ))}
      </ListCard>
      <ConfirmDialog
        open={asking}
        title={t('silence-all-question')}
        names={items.map((track) => track.title)}
        confirm={t('silence-trim-all-button')}
        danger
        onConfirm={() => {
          setAsking(false);
          void run(items.map((track) => track.track_id));
        }}
        onClose={() => setAsking(false)}
      >
        <p className="text-small text-muted">{t('silence-all-hint')}</p>
      </ConfirmDialog>
    </>
  );
}

function Row({
  track,
  busy,
  trimming,
  onTrim,
  onLeave,
}: {
  track: SilentTrack;
  busy: boolean;
  trimming: boolean;
  onTrim: () => void;
  onLeave: () => void;
}) {
  const t = useT();
  const lines = useSilenceTexts()(track);
  return (
    <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2.5 p-2.5">
      <div className="min-w-0 flex-1 basis-52">
        <p className="text-body font-[560] break-words text-ink">
          <bdi>{track.title}</bdi>
        </p>
        <p className="text-caption break-words text-muted">
          <bdi>{[track.artist, track.album].filter(Boolean).join(' — ')}</bdi>
        </p>
        {lines.map((line) => (
          <p key={line} className="text-small text-ink">
            {line}
          </p>
        ))}
      </div>
      <div className="flex flex-wrap gap-2">
        <Button size="sm" icon={Scissors} loading={trimming} disabled={busy} onClick={onTrim}>
          {t('silence-trim-button')}
        </Button>
        <Button size="sm" variant="ghost" disabled={busy} onClick={onLeave}>
          {t('silence-leave-button')}
        </Button>
      </div>
    </div>
  );
}
