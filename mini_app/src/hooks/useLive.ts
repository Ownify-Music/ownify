import { createContext, useContext } from 'react';

/** How often to ask while the server tells of every change by itself. */
const LIVE_POLL_MS = 60_000;

/** Whether the server tells this page what changes (`LiveUpdatesProvider`). */
export const LiveContext = createContext(false);

/** How often to ask again: `interval`, or rarely while nothing can be missed. */
export function usePollInterval(interval: number): number {
  return useContext(LiveContext) ? Math.max(interval, LIVE_POLL_MS) : interval;
}
