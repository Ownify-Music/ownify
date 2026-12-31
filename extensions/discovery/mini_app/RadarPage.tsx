import { Radar } from 'lucide-react';
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import type { ExtensionJob } from '../../api/types';
import {
  Button,
  EmptyState,
  Notice,
  Page,
  ProgressBar,
  Skeleton,
  useErrorText,
  useExtensionJob,
  useFormat,
  useLibraryLookup,
  useProblemText,
  useT,
} from '../../ui';
import BasisPicker, { basisParams, type Basis } from './Basis';
import PickCard from './PickCard';
import { pickId, RADAR, usePreviews, type Selection } from './radar';

const GRID = 'grid grid-cols-1 gap-3 @medium:grid-cols-2 @expanded:grid-cols-3';

function Generating({ job }: { job: ExtensionJob<Selection> | null }) {
  const t = useT();
  return (
    <>
      <div className="flex flex-col gap-2" role="status">
        {job?.note ? (
          <p dir="auto" className="text-body font-medium text-ink">
            {job.note}
          </p>
        ) : null}
        <p className="text-small text-muted">{t('discovery-wait')}</p>
        <ProgressBar percent={job?.progress ?? 0} label={t('discovery-title')} />
      </div>
      <Placeholders />
    </>
  );
}

function Placeholders() {
  return (
    <div aria-hidden className={GRID}>
      {Array.from({ length: 5 }, (_, index) => (
        <div
          key={index}
          className="flex flex-col gap-2.5 rounded-card border border-line bg-surface p-3.5"
        >
          <div className="flex gap-3">
            <Skeleton className="size-18 shrink-0" />
            <div className="flex flex-1 flex-col gap-2">
              <Skeleton className="h-4 w-4/5" />
              <Skeleton className="h-3 w-3/5" />
            </div>
          </div>
          <Skeleton className="h-8 w-2/5" />
        </div>
      ))}
    </div>
  );
}

function Picks({ job, selection }: { job: ExtensionJob; selection: Selection }) {
  const t = useT();
  const format = useFormat();
  const owned = useLibraryLookup(selection.picks);
  const { playing, toggle } = usePreviews();
  return (
    <>
      <p className="line-clamp-2 text-small break-words text-muted" data-truncate>
        {selection.about
          ? t('discovery-about', { name: selection.about })
          : t('discovery-about-recent')}
        {' · '}
        {format.relativeTime(job.created_at)}
      </p>
      <div className={GRID}>
        {selection.picks.map((pick, index) => (
          <PickCard
            key={pickId(pick)}
            pick={pick}
            albumId={owned[index]}
            playing={playing}
            onListen={toggle}
          />
        ))}
      </div>
      <p className="text-caption text-muted">{t('discovery-source-note')}</p>
    </>
  );
}

/**
 * Tracks the library does not have. The page shows the last selection; a new
 * one is made on demand only, because it asks the language model.
 */
export default function RadarPage() {
  const t = useT();
  const errorText = useErrorText();
  const problemText = useProblemText();
  const [params, setParams] = useSearchParams();
  const album = params.get('album');
  // a selection made from the page of an album or in the bot
  const shownId = params.get('job');
  const [basis, setBasis] = useState<Basis>({
    kind: album ? 'album' : 'recent',
    albumId: album,
    songs: [],
  });
  const own = useExtensionJob<Selection>(RADAR, 'pick', { latest: shownId === null });
  const similar = useExtensionJob<Selection>(RADAR, 'similar', { jobId: shownId });
  const shown = shownId === null ? own : similar;
  const { job } = shown;
  const chosen = basisParams(basis);

  const start = () => {
    if (!chosen) return;
    own.start(chosen);
    if (shownId !== null) setParams({}, { replace: true });
  };

  return (
    <Page
      title={t('discovery-title')}
      actions={
        <Button
          variant="primary"
          icon={Radar}
          loading={shown.isRunning}
          disabled={!chosen}
          onClick={start}
        >
          {t('discovery-new-button')}
        </Button>
      }
    >
      <BasisPicker basis={basis} onChange={setBasis} />
      {shown.error ? <Notice tone="bad">{errorText(shown.error)}</Notice> : null}
      {job?.state === 'failed' && !shown.isRunning ? (
        <Notice tone="warn">
          <span dir="auto">{job.message ?? problemText({ code: job.error_code })}</span>
        </Notice>
      ) : null}
      {shown.isRunning ? (
        <Generating job={job?.state === 'running' ? job : null} />
      ) : shown.isPending ? (
        <Placeholders />
      ) : job?.data ? (
        <Picks key={job.id} job={job} selection={job.data} />
      ) : !job && !shown.error ? (
        <EmptyState
          icon={Radar}
          title={t('discovery-empty')}
          hint={t('discovery-empty-hint')}
        />
      ) : null}
    </Page>
  );
}
