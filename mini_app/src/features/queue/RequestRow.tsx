import { ListMusic, Music } from 'lucide-react';
import type { ReactNode } from 'react';
import { requestPath } from '../../api/paths';
import { useRequestTitle } from '../../api/requestTitle';
import type { QueueItem } from '../../api/types';
import Cover from '../../components/Cover';
import FailureReason from '../../components/FailureReason';
import ListRow from '../../components/ListRow';
import ProgressBar from '../../components/ProgressBar';
import Slot from '../../components/Slot';
import StatusChip from '../../components/StatusChip';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';

/** The picture of a request that has no cover yet, by its type. */
export function requestIcon(type: string) {
  if (type === 'playlist') return ListMusic;
  return type === 'track' ? Music : undefined;
}

/** A request of the queue or the history. */
export default function RequestRow({
  item,
  selected = false,
  replace = false,
  trailing,
}: {
  item: QueueItem;
  selected?: boolean;
  replace?: boolean;
  trailing?: ReactNode;
}) {
  const t = useT();
  const format = useFormat();
  const title = useRequestTitle()(item);
  return (
    <ListRow
      to={requestPath(item.request_id)}
      replace={replace}
      selected={selected}
      thumb={
        <Cover
          slot="thumb"
          id={item.cover_art_id}
          alt=""
          icon={requestIcon(item.request_type)}
        />
      }
      title={title}
      subtitle={
        <span className="inline-flex max-w-full gap-1.5">
          <span>{format.relativeTime(item.created_at)}</span>
          <Slot name="queue.item" item={item} />
        </span>
      }
      trailing={trailing}
    >
      <div className="mt-1.5 flex flex-col items-start gap-1.5">
        <StatusChip status={item.status} />
        {item.deleted_at ? (
          <p className="text-caption text-muted">{t('deletion-mark')}</p>
        ) : null}
        {item.percent != null ? (
          <ProgressBar percent={item.percent} label={title} />
        ) : null}
        <FailureReason of={item} />
      </div>
    </ListRow>
  );
}
