import { extensionStatuses } from '../extensions';
import type { StatusCaption } from '../extensions/types';
import { useT } from '../i18n/useT';
import Chip from './Chip';

const CORE_STATUSES: Record<string, StatusCaption> = {
  queued: { label: 'request-status-queued', tone: 'idle' },
  importing: { label: 'request-status-importing', tone: 'info' },
  imported: { label: 'request-status-imported', tone: 'info' },
  processing_lyrics: { label: 'request-status-processing_lyrics', tone: 'info' },
  completed: { label: 'request-status-completed', tone: 'ok' },
  completed_partial: { label: 'request-status-completed_partial', tone: 'warn' },
  failed: { label: 'request-status-failed', tone: 'bad' },
  cancelled: { label: 'request-status-cancelled', tone: 'idle' },
};

// read while rendering: which extensions run is known only once the server has
// answered
function captionOf(status: string): StatusCaption | undefined {
  return CORE_STATUSES[status] ?? extensionStatuses()[status];
}

/** The name of a status; one nobody knows shows as it is. */
export function useStatusLabel(): (status: string) => string {
  const t = useT();
  return (status) => {
    const caption = captionOf(status);
    return caption ? t(caption.label) : status;
  };
}

/** The status of a request in the colour of its meaning. */
export default function StatusChip({ status }: { status: string }) {
  const label = useStatusLabel();
  return <Chip tone={captionOf(status)?.tone}>{label(status)}</Chip>;
}
