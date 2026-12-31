import { useQuery } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import { tmaGet } from '../../api/client';
import type { ServerUse, Use, UsageView, UseByPeriod } from '../../api/types';
import ProgressBar from '../../components/ProgressBar';
import { InfoRow, SettingsGroup } from '../../components/SettingRow';
import { Skeleton } from '../../components/Skeleton';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';

const PERIODS = ['today', 'week', 'month'] as const;
/** The first are those that used the most. */
const ROWS = 5;

/** What the language model was used for: one's own, and the server's. */
export default function UsageGroup() {
  const t = useT();
  const usage = useQuery({
    queryKey: ['usage'],
    queryFn: () => tmaGet<UsageView>('/usage'),
    retry: false,
  });
  // the numbers are nothing to act on: without them the group is not there
  if (usage.isError) return null;
  if (usage.isPending) {
    return (
      <SettingsGroup title={t('usage-title')}>
        <Skeleton className="m-3.5 h-28" />
      </SettingsGroup>
    );
  }
  const { own, server } = usage.data;
  const { month } = server ?? own;
  return (
    <SettingsGroup title={t('usage-title')}>
      {server ? <Server use={server} /> : <Periods use={own} />}
      {server && server.people.length > 1 ? (
        <Shares
          title={t('usage-by-person')}
          rows={server.people.map(({ telegram_user_id: id, name, use }) => ({
            key: String(id),
            name: name ?? String(id),
            use,
          }))}
        />
      ) : null}
      {server ? (
        <>
          <Shares title={t('usage-by-module')} rows={server.extensions.map(named)} />
          <Shares title={t('usage-by-model')} rows={server.models.map(named)} />
        </>
      ) : null}
      {month.cost_usd === null && month.calls > 0 ? (
        <p className="p-3.5 text-caption break-words text-muted">{t('usage-no-prices')}</p>
      ) : null}
    </SettingsGroup>
  );
}

interface Share {
  key: string;
  name: string;
  use: Use;
}

function named({ name, use }: { name: string; use: Use }): Share {
  return { key: name, name, use };
}

function Server({ use }: { use: ServerUse }) {
  const t = useT();
  const format = useFormat();
  const { budget_usd: budget, spent_today_usd: spent } = use;
  return (
    <>
      <p className="px-3.5 py-2.5 text-caption text-muted">{t('usage-everyone')}</p>
      <Periods use={use} />
      {budget ? (
        <div className="flex flex-col gap-2 p-3.5">
          <p className={`text-small ${use.paused ? 'text-warn' : 'text-ink'}`}>
            {t('usage-budget', {
              spent: format.money(spent ?? 0),
              budget: format.money(budget),
            })}
          </p>
          <ProgressBar
            percent={Math.min(((spent ?? 0) / budget) * 100, 100)}
            label={t('limit-budget')}
            tone={use.paused ? 'warn' : 'accent'}
          />
          {use.paused ? (
            <p className="text-caption text-muted">{t('problem-translation_paused')}</p>
          ) : null}
        </div>
      ) : null}
    </>
  );
}

function Periods({ use }: { use: UseByPeriod }) {
  const t = useT();
  return PERIODS.map((period) => (
    <InfoRow
      key={period}
      label={t(`usage-${period}`)}
      description={<Counts use={use[period]} calls />}
    >
      <Cost use={use[period]} />
    </InfoRow>
  ));
}

function Shares({ title, rows }: { title: ReactNode; rows: Share[] }) {
  if (rows.length === 0) return null;
  return (
    <div className="flex flex-col gap-2 p-3.5">
      <p className="text-body font-[560] text-ink">{title}</p>
      <ul className="flex flex-col gap-1.5">
        {rows.slice(0, ROWS).map(({ key, name, use }) => (
          <li key={key} className="flex flex-wrap items-baseline gap-x-3">
            <bdi className="min-w-0 flex-1 basis-32 text-small break-words text-ink">
              {name}
            </bdi>
            {/* one piece: the cost never stands alone on a line */}
            <span className="ms-auto flex items-baseline gap-x-3 whitespace-nowrap">
              <span className="text-caption text-muted">
                <Counts use={use} />
              </span>
              <Cost use={use} />
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Counts({ use, calls = false }: { use: Use; calls?: boolean }) {
  const t = useT();
  const tokens = t('usage-tokens', { count: use.tokens });
  return calls ? `${tokens} · ${t('usage-calls', { count: use.calls })}` : tokens;
}

function Cost({ use }: { use: Use }) {
  const format = useFormat();
  if (use.cost_usd === null) return null;
  return (
    <span className="text-small text-ink tabular-nums">{format.money(use.cost_usd)}</span>
  );
}
