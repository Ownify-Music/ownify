import type { QueryKey } from '@tanstack/react-query';
import type { ServerEvent } from '../api/events';
import { LIBRARY_KEYS } from '../hooks/useInvalidate';
import { ME_KEY } from '../hooks/useMe';
import { QUEUE_KEY } from '../hooks/useQueue';
import { SETTINGS_KEY } from '../hooks/useUserSettings';

const LIBRARY: QueryKey[] = [...LIBRARY_KEYS, ['album'], ['track']];
const SETTINGS: QueryKey[] = [SETTINGS_KEY, ['server-settings'], ME_KEY];

function startsWith(key: QueryKey, start: QueryKey): boolean {
  return start.every((part, index) => key[index] === part);
}

/** Whether what is kept under `key` is out of date after `event`. */
export function concerns(event: ServerEvent, key: QueryKey, dataId?: unknown): boolean {
  switch (event.name) {
    case 'request': {
      const { id, parent_id: parent, status } = event.data;
      if (startsWith(key, QUEUE_KEY)) return true;
      if (key[0] === 'request') return key[1] === id || key[1] === parent;
      // the history shows no progress
      return key[0] === 'history' && status !== null;
    }
    case 'question':
      return (
        startsWith(key, QUEUE_KEY) || startsWith(key, ['request', event.data.request_id])
      );
    case 'library':
      return LIBRARY.some((start) => startsWith(key, start));
    case 'settings':
      return SETTINGS.some((start) => startsWith(key, start));
    case 'job':
      return key[0] === 'extension-job' && dataId === event.data.id;
    default:
      return false;
  }
}
