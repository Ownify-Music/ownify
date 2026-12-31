import { ListMusic, MousePointerClick } from 'lucide-react';
import { useParams } from 'react-router-dom';
import { MoreLink, Section } from '../../components/Card';
import EmptyState from '../../components/EmptyState';
import { ListCard } from '../../components/ListRow';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import { RowsSkeleton } from '../../components/Skeleton';
import { useQueue } from '../../hooks/useQueue';
import { useT } from '../../i18n/useT';
import { QUEUE_POLL_MS, useRecentlyFinished } from './hooks';
import QueueViews from './QueueViews';
import RequestDetailPage from './RequestDetailPage';
import RequestRow from './RequestRow';

const RECENT = 5;

function RequestLists({ selected }: { selected: string | undefined }) {
  const t = useT();
  const queue = useQueue(QUEUE_POLL_MS);
  const recent = useRecentlyFinished(RECENT);
  const row = { replace: selected !== undefined };

  return (
    <Page title={t('nav-queue')}>
      <QueueViews view="active" />
      {queue.isPending ? (
        <RowsSkeleton rows={3} />
      ) : queue.isError ? (
        <QueryError query={queue} />
      ) : queue.data.items.length === 0 ? (
        <EmptyState
          icon={ListMusic}
          title={t('queue-empty-title')}
          hint={t('queue-empty-hint')}
        />
      ) : (
        <ListCard>
          {queue.data.items.map((item) => (
            <RequestRow
              key={item.request_id}
              item={item}
              selected={item.request_id === selected}
              {...row}
            />
          ))}
        </ListCard>
      )}
      {recent.data && recent.data.length > 0 ? (
        <Section
          title={t('queue-recent')}
          more={<MoreLink to="/queue/history">{t('queue-all-history')}</MoreLink>}
        >
          <ListCard>
            {recent.data.map((item) => (
              <RequestRow
                key={item.request_id}
                item={item}
                selected={item.request_id === selected}
                {...row}
              />
            ))}
          </ListCard>
        </Section>
      ) : null}
    </Page>
  );
}

/**
 * The requests and the chosen one: side by side in a wide window, each with a
 * scroll of its own; on a narrower one the request is a page (`/queue/:id`).
 */
export default function QueuePage() {
  const t = useT();
  const { requestId } = useParams();
  const column = '@split:min-h-0 @split:overflow-y-auto';
  return (
    <div className="@split:grid @split:h-full @split:grid-cols-[minmax(340px,2fr)_3fr]">
      <div
        className={`${column} @split:border-e @split:border-line ${
          requestId ? 'hidden @split:block' : ''
        }`}
      >
        <RequestLists selected={requestId} />
      </div>
      <div className={`${column} ${requestId ? '' : 'hidden @split:block'}`}>
        {requestId ? (
          <RequestDetailPage key={requestId} requestId={requestId} />
        ) : (
          <EmptyState icon={MousePointerClick} title={t('queue-select')} />
        )}
      </div>
    </div>
  );
}
