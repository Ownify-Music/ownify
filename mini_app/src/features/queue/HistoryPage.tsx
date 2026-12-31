import { History } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { itemsOnce } from '../../api/pages';
import Button from '../../components/Button';
import EmptyState from '../../components/EmptyState';
import EndlessList from '../../components/EndlessList';
import { ListCard } from '../../components/ListRow';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import SearchField from '../../components/SearchField';
import Select from '../../components/Select';
import { RowsSkeleton } from '../../components/Skeleton';
import { useDebounced } from '../../hooks/useDebounced';
import { useT } from '../../i18n/useT';
import { HISTORY_STATUSES, useHistory, useRetry } from './hooks';
import QueueViews from './QueueViews';
import RequestRow from './RequestRow';

// the longest search the server takes
const MAX_WORDS = 200;

/** Everything the user asked for, searched by artist or title. */
export default function HistoryPage() {
  const t = useT();
  // in the address: coming back from a request finds the same list
  const [params, setParams] = useSearchParams();
  const [words, setWords] = useState(params.get('q') ?? '');
  const status = HISTORY_STATUSES.find((value) => value === params.get('status')) ?? null;
  const searched = useDebounced(words.trim());
  const history = useHistory(searched, status);
  const retry = useRetry();
  const items = itemsOnce(history.data?.pages, (item) => item.request_id);

  const show = (next: { q?: string; status?: string | null }) => {
    const wanted = { q: searched, status, ...next };
    setParams(
      { ...(wanted.q && { q: wanted.q }), ...(wanted.status && { status: wanted.status }) },
      { replace: true },
    );
  };
  useEffect(() => {
    if (searched !== (params.get('q') ?? '')) show({ q: searched });
    // only what was typed moves into the address
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searched]);

  return (
    <Page title={t('nav-queue')} width="text">
      <QueueViews view="history" />
      <div className="flex flex-wrap gap-2.5">
        <div className="flex min-w-0 flex-1 basis-60">
          <SearchField
            value={words}
            onChange={setWords}
            placeholder={t('history-field')}
            maxLength={MAX_WORDS}
          />
        </div>
        <Select
          label={t('history-filter')}
          options={[
            { value: 'any', label: t('history-any-status') },
            ...HISTORY_STATUSES.map((value) => ({
              value,
              label: t(`request-status-${value}`),
            })),
          ]}
          value={status ?? 'any'}
          onChange={(value) => show({ status: value === 'any' ? null : value })}
        />
      </div>
      {history.isPending ? (
        <RowsSkeleton rows={6} />
      ) : items.length > 0 ? (
        <>
          <ListCard>
            {items.map((item) => (
              <RequestRow
                key={item.request_id}
                item={item}
                trailing={
                  item.can_retry ? (
                    <Button
                      size="sm"
                      loading={retry.isPending && retry.variables === item.request_id}
                      disabled={retry.isPending}
                      onClick={() => retry.mutate(item.request_id)}
                    >
                      {t('retry')}
                    </Button>
                  ) : null
                }
              />
            ))}
          </ListCard>
          <EndlessList
            hasMore={history.hasNextPage}
            loading={history.isFetchingNextPage}
            failed={history.isFetchNextPageError}
            onMore={() => void history.fetchNextPage()}
          />
        </>
      ) : history.isError ? (
        <QueryError query={history} />
      ) : searched || status ? (
        <EmptyState
          icon={History}
          title={t('history-none-match')}
          action={
            <Button
              onClick={() => {
                setWords('');
                setParams({}, { replace: true });
              }}
            >
              {t('clear-filters-button')}
            </Button>
          }
        />
      ) : (
        <EmptyState
          icon={History}
          title={t('history-empty-title')}
          hint={t('queue-empty-hint')}
        />
      )}
    </Page>
  );
}
