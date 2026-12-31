import { useState, type ReactNode } from 'react';
import type { InboxLeftFile, InboxReport } from '../../api/types';
import Button from '../../components/Button';
import Card, { Section } from '../../components/Card';
import Notice from '../../components/Notice';
import RowsCard from '../../components/RowsCard';
import StatGrid from '../../components/StatGrid';
import { SegmentedControl } from '../../components/Tabs';
import { useT } from '../../i18n/useT';
import { type Decision, type Decisions } from './inbox';

// a list longer than this grows by a button
const SHOWN = 50;

const STOPPED: Record<string, string> = {
  cancelled: 'import-cancelled',
  disk_full: 'import-disk-full',
  failed: 'import-failed',
};

/** What an import brought or would bring, and the files it left. */
export default function InboxResult({
  report,
  decisions,
  onDecide,
}: {
  report: InboxReport;
  decisions: Decisions;
  onDecide: (path: string, decision: Decision) => void;
}) {
  const t = useT();
  const { counts } = report;
  const added = (counts.imported ?? 0) + (counts.replaced ?? 0);
  const stopped = STOPPED[report.state];
  const nothing = report.files_total === 0 && report.state === 'finished';
  return (
    <>
      {stopped ? <Notice tone="warn">{t(stopped)}</Notice> : null}
      {nothing ? (
        <Notice tone="idle">{t('import-nothing-new')}</Notice>
      ) : (
        <Card className="flex flex-col gap-3">
          <p className="text-small text-muted">
            {t(report.dry_run ? 'import-result-check' : 'import-result-done')}
          </p>
          <StatGrid
            stats={[
              { label: t('import-stat-new'), value: added },
              { label: t('import-stat-present'), value: counts.present ?? 0 },
              { label: t('import-stat-left'), value: report.left_total },
            ]}
          />
        </Card>
      )}
      {report.settling > 0 ? (
        <Notice tone="info">{t('import-settling', { count: report.settling })}</Notice>
      ) : null}
      {report.recognition_failed ? (
        <Notice tone="warn">{t('import-recognition-failed')}</Notice>
      ) : null}
      {report.left.length > 0 ? (
        <Section title={t('import-left-title')}>
          <Growing items={report.left}>
            {(file) => (
              <LeftRow
                key={file.path}
                file={file}
                decision={decisions[file.path] ?? 'skip'}
                onDecide={(decision) => onDecide(file.path, decision)}
              />
            )}
          </Growing>
        </Section>
      ) : null}
      {report.albums.length > 0 ? (
        <Section title={t('import-albums-title')}>
          <Growing items={report.albums}>
            {(album) => (
              <li key={`${album.target}/${album.title}`} className="px-3.5 py-2.5">
                <bdi className="block text-body font-[560] break-words text-ink">
                  {album.album_name ?? album.title}
                </bdi>
                <bdi className="block text-caption break-words text-muted">
                  {album.artist_name}
                </bdi>
              </li>
            )}
          </Growing>
        </Section>
      ) : null}
    </>
  );
}

/** A list that shows its beginning, and more on demand. */
function Growing<T>({
  items,
  children,
}: {
  items: T[];
  children: (item: T) => ReactNode;
}) {
  const t = useT();
  const [shown, setShown] = useState(SHOWN);
  return (
    <>
      <RowsCard as="ul">
        {items.slice(0, shown).map(children)}
      </RowsCard>
      {items.length > shown ? (
        <Button size="sm" onClick={() => setShown(shown + SHOWN)} className="self-start">
          {t('load-more-button')}
        </Button>
      ) : null}
    </>
  );
}

function LeftRow({
  file,
  decision,
  onDecide,
}: {
  file: InboxLeftFile;
  decision: Decision;
  onDecide: (decision: Decision) => void;
}) {
  const t = useT();
  const reason = `import-reason-${file.outcome.replaceAll('_', '-')}`;
  return (
    <li className="flex flex-col gap-1.5 px-3.5 py-2.5">
      <bdi className="text-small font-[560] break-words text-ink">{file.path}</bdi>
      <p className="text-caption text-muted">
        {t(t.has(reason) ? reason : 'import-reason-failed')}
      </p>
      {file.outcome === 'conflict' ? (
        <>
          {file.existing ? (
            <bdi className="text-caption break-words text-muted">{file.existing}</bdi>
          ) : null}
          <SegmentedControl
            label={file.path}
            options={[
              { value: 'skip', label: t('import-decide-skip') },
              { value: 'replace', label: t('import-decide-replace') },
              { value: 'keep_both', label: t('import-decide-both') },
            ]}
            value={decision}
            onChange={onDecide}
          />
        </>
      ) : null}
    </li>
  );
}
