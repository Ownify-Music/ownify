import { CircleCheck, CircleMinus, CircleX, RefreshCw, TriangleAlert } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import type { CheckView } from '../../api/types';
import Button from '../../components/Button';
import Card from '../../components/Card';
import Chip from '../../components/Chip';
import Icon from '../../components/Icon';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import { RowsSkeleton } from '../../components/Skeleton';
import { useCheckAgain, useChecks, useCheckText } from '../../hooks/useChecks';
import { useT } from '../../i18n/useT';

const ICONS: Record<CheckView['state'], { icon: LucideIcon; tone: string }> = {
  ok: { icon: CircleCheck, tone: 'text-ok' },
  off: { icon: CircleMinus, tone: 'text-idle' },
  warning: { icon: TriangleAlert, tone: 'text-warn' },
  failed: { icon: CircleX, tone: 'text-bad' },
};

/** What works on the server, what does not and what is not set up. */
export default function DoctorPage() {
  const t = useT();
  const checks = useChecks();
  const again = useCheckAgain();
  const problems = checks.data?.problems ?? 0;
  return (
    <Page
      title={t('checks-title')}
      width="text"
      actions={
        checks.data ? (
          <Button
            icon={RefreshCw}
            loading={again.isPending}
            onClick={() => again.mutate()}
          >
            {t('checks-again-button')}
          </Button>
        ) : null
      }
    >
      {checks.isPending ? (
        <RowsSkeleton rows={8} />
      ) : checks.isError ? (
        <QueryError query={checks} />
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1" role="status">
            <Chip tone={problems > 0 ? 'warn' : 'ok'}>
              {problems > 0
                ? t('checks-problems', { count: problems })
                : t('checks-all-good')}
            </Chip>
            {again.isSuccess ? (
              <span className="text-small text-muted">{t('checks-just-now')}</span>
            ) : null}
          </div>
          <Card flat className="py-1">
            <ul className="divide-y divide-line">
              {checks.data.items.map((check) => (
                <Row key={`${check.extension}-${check.name}`} check={check} />
              ))}
            </ul>
          </Card>
        </>
      )}
    </Page>
  );
}

function Row({ check }: { check: CheckView }) {
  const { name, state } = useCheckText()(check);
  const { icon, tone } = ICONS[check.state];
  return (
    <li className="flex min-h-11 items-start gap-3 py-2.5">
      <Icon icon={icon} size={20} className={`mt-0.5 shrink-0 ${tone}`} />
      <div className="min-w-0 flex-1">
        <p className="text-body font-[560] break-words text-ink">
          <bdi>{name}</bdi>
        </p>
        {state ? <p className="text-small break-words text-muted">{state}</p> : null}
      </div>
    </li>
  );
}
