import { useQuery } from '@tanstack/react-query';
import { ListMusic } from 'lucide-react';
import { tmaGet } from '../../api/client';
import { requestPath } from '../../api/paths';
import { useRequestTitle } from '../../api/requestTitle';
import type { EveryonesQueue, EveryonesRequest } from '../../api/types';
import Cover from '../../components/Cover';
import EmptyState from '../../components/EmptyState';
import ListRow, { ListCard } from '../../components/ListRow';
import Page from '../../components/Page';
import ProgressBar from '../../components/ProgressBar';
import QueryError from '../../components/QueryError';
import { RowsSkeleton } from '../../components/Skeleton';
import StatusChip from '../../components/StatusChip';
import { useFormat } from '../../i18n/format';
import { usePollInterval } from '../../hooks/useLive';
import { useT } from '../../i18n/useT';
import { QUEUE_POLL_MS } from './hooks';
import QueueViews from './QueueViews';
import { requestIcon } from './RequestRow';

/** A request of somebody: a title and its state; only one's own opens. */
function EveryonesRow({ item }: { item: EveryonesRequest }) {
  const t = useT();
  const format = useFormat();
  const title = useRequestTitle()(item);
  const who = item.own ? t('people-you-chip') : (item.person ?? t('queue-somebody'));
  return (
    <ListRow
      to={item.request_id ? requestPath(item.request_id) : undefined}
      thumb={<Cover slot="thumb" id={null} alt="" icon={requestIcon(item.request_type)} />}
      title={title}
      subtitle={
        <>
          <bdi>{who}</bdi> · {format.relativeTime(item.created_at)}
        </>
      }
    >
      <div className="mt-1.5 flex flex-col items-start gap-1.5">
        <StatusChip status={item.status} />
        {item.percent != null ? (
          <ProgressBar percent={item.percent} label={title} />
        ) : null}
      </div>
    </ListRow>
  );
}

/** What is under way for everybody who uses the server. */
export default function EveryonePage() {
  const t = useT();
  const refetchInterval = usePollInterval(QUEUE_POLL_MS);
  const queue = useQuery({
    queryKey: ['queue', 'everyone'],
    queryFn: () => tmaGet<EveryonesQueue>('/queue/everyone'),
    refetchInterval,
  });
  return (
    <Page title={t('nav-queue')}>
      <QueueViews view="everyone" />
      {queue.isPending ? (
        <RowsSkeleton rows={3} />
      ) : queue.isError ? (
        <QueryError query={queue} />
      ) : queue.data.items.length === 0 ? (
        <EmptyState
          icon={ListMusic}
          title={t('queue-empty-title')}
          hint={t('queue-everyone-empty')}
        />
      ) : (
        <ListCard>
          {queue.data.items.map((item, index) => (
            <EveryonesRow key={item.request_id ?? `other-${index}`} item={item} />
          ))}
        </ListCard>
      )}
    </Page>
  );
}
