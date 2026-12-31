import { FolderInput, FolderOpen, Search, Square } from 'lucide-react';
import { useId, useState } from 'react';
import type { InboxReport, InboxStatus } from '../../api/types';
import Button from '../../components/Button';
import Card from '../../components/Card';
import Page from '../../components/Page';
import ProgressBar from '../../components/ProgressBar';
import QueryError from '../../components/QueryError';
import RowsCard from '../../components/RowsCard';
import { RowsSkeleton } from '../../components/Skeleton';
import Switch from '../../components/Switch';
import { SegmentedControl } from '../../components/Tabs';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';
import {
  useInbox,
  useOpenFiles,
  useStartInbox,
  useStopInbox,
  validDecisions,
  type Decisions,
} from './inbox';
import InboxResult from './InboxResult';

/** Own files from the import folder into the library; for administrators. */
export default function InboxPage() {
  const t = useT();
  const inbox = useInbox();
  return (
    <Page title={t('import-title')} width="text">
      {inbox.isPending ? (
        <RowsSkeleton rows={4} />
      ) : inbox.isError && !inbox.data ? (
        <QueryError query={inbox} />
      ) : inbox.data ? (
        <Inbox status={inbox.data} />
      ) : null}
    </Page>
  );
}

function Inbox({ status }: { status: InboxStatus }) {
  const t = useT();
  const openFiles = useOpenFiles();
  const start = useStartInbox();
  const [move, setMove] = useState(status.strategy === 'move');
  const [translate, setTranslate] = useState(status.translate);
  const [decisions, setDecisions] = useState<Decisions>({});
  const { report } = status;
  const begin = (dryRun: boolean) =>
    start.mutate({
      dry_run: dryRun,
      strategy: move ? 'move' : status.strategy === 'move' ? 'hardlink' : status.strategy,
      translate,
      choices: validDecisions(decisions, report?.left ?? []),
    });

  return (
    <>
      <div className="flex flex-col items-start gap-3">
        <p className="text-small text-muted">
          {t('import-intro')} <bdi className="font-mono break-all">{status.folder}</bdi>
        </p>
        {status.files_enabled ? (
          <Button
            icon={FolderOpen}
            loading={openFiles.isPending}
            onClick={() => openFiles.mutate()}
          >
            {t('import-open-files-button')}
          </Button>
        ) : null}
      </div>
      {status.running && report ? (
        <Running report={report} />
      ) : (
        <>
          <Options
            move={move}
            onMove={setMove}
            translate={translate}
            onTranslate={setTranslate}
          />
          <div className="flex flex-wrap gap-2">
            <Button
              variant="primary"
              icon={FolderInput}
              loading={start.isPending && !start.variables.dry_run}
              disabled={start.isPending}
              onClick={() => begin(false)}
            >
              {t('import-start-button')}
            </Button>
            <Button
              icon={Search}
              loading={start.isPending && start.variables.dry_run}
              disabled={start.isPending}
              onClick={() => begin(true)}
            >
              {t('import-check-button')}
            </Button>
          </div>
          {report ? (
            <InboxResult
              key={report.id}
              report={report}
              decisions={decisions}
              onDecide={(path, decision) =>
                setDecisions((before) => ({ ...before, [path]: decision }))
              }
            />
          ) : null}
        </>
      )}
    </>
  );
}

function Options({
  move,
  onMove,
  translate,
  onTranslate,
}: {
  move: boolean;
  onMove: (move: boolean) => void;
  translate: boolean;
  onTranslate: (translate: boolean) => void;
}) {
  const t = useT();
  const switchId = useId();
  return (
    <RowsCard>
      <div className="flex flex-col gap-2 p-3.5">
        <p className="text-body font-[560] text-ink">{t('import-originals')}</p>
        <SegmentedControl
          label={t('import-originals')}
          options={[
            { value: 'keep', label: t('import-originals-keep') },
            { value: 'move', label: t('import-originals-move') },
          ]}
          value={move ? 'move' : 'keep'}
          onChange={(value) => onMove(value === 'move')}
        />
        <p className="text-caption text-muted">
          {t(move ? 'import-originals-move-hint' : 'import-originals-keep-hint')}
        </p>
      </div>
      <div className="flex items-center justify-between gap-4 p-3.5">
        <div className="min-w-0">
          <p id={switchId} className="text-body font-[560] text-ink">
            {t('import-translate')}
          </p>
          <p className="text-caption text-muted">{t('import-translate-hint')}</p>
        </div>
        <Switch labelledBy={switchId} checked={translate} onChange={onTranslate} />
      </div>
    </RowsCard>
  );
}

function Running({ report }: { report: InboxReport }) {
  const t = useT();
  const format = useFormat();
  const stop = useStopInbox();
  const title = t(report.dry_run ? 'import-checking' : 'import-running');
  const { files_done: done, files_total: total } = report;
  return (
    <Card className="flex flex-col gap-3">
      <div role="status">
        <p className="text-body font-[560] text-ink">{title}</p>
        {report.current ? (
          <bdi className="block text-caption break-words text-muted">{report.current}</bdi>
        ) : null}
      </div>
      <ProgressBar percent={total > 0 ? (done / total) * 100 : 0} label={title} />
      <div className="flex items-center justify-between gap-3">
        <span className="text-small text-muted tabular-nums">
          {format.number(done)} / {format.number(total)}
        </span>
        <Button
          size="sm"
          icon={Square}
          loading={stop.isPending || stop.isSuccess}
          onClick={() => stop.mutate()}
        >
          {t('import-stop-button')}
        </Button>
      </div>
    </Card>
  );
}
