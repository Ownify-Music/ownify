import { useQueryClient, type Query } from '@tanstack/react-query';
import { useEffect, useState, type ReactNode } from 'react';
import { followServer, type ServerEvent } from '../api/events';
import type { ExtensionJob } from '../api/types';
import { LiveContext } from '../hooks/useLive';
import { concerns } from './liveQueries';

/** Events that come together are answered together. */
const GATHERED_MS = 400;

/**
 * Reads again what the server says has changed, whoever changed it: the bot,
 * another device, a finished request.
 */
export function LiveUpdatesProvider({ children }: { children: ReactNode }) {
  const client = useQueryClient();
  const [live, setLive] = useState(false);

  useEffect(() => {
    let gathered: ServerEvent[] = [];
    let timer: number | undefined;

    const readAgain = () => {
      timer = undefined;
      // an answer from before a change that is being saved would undo it
      if (client.isMutating() > 0) {
        timer = window.setTimeout(readAgain, GATHERED_MS);
        return;
      }
      const events = gathered;
      gathered = [];
      void client.invalidateQueries({
        predicate: (query: Query) => {
          const job = query.state.data as Partial<ExtensionJob> | null | undefined;
          return events.some((event) => concerns(event, query.queryKey, job?.id));
        },
      });
    };

    const stop = followServer({
      onEvent: (event) => {
        gathered.push(event);
        timer ??= window.setTimeout(readAgain, GATHERED_MS);
      },
      onOpen: (again) => {
        setLive(true);
        if (again) void client.invalidateQueries();
      },
      onClosed: () => setLive(false),
    });
    return () => {
      stop();
      window.clearTimeout(timer);
    };
  }, [client]);

  return <LiveContext.Provider value={live}>{children}</LiveContext.Provider>;
}
