import { ApiError, tmaStream } from './client';

/** What a stream of the server tells: the name says what to read again. */
export type ServerEvent =
  | {
      name: 'request';
      data: {
        id: string;
        /** The playlist it is a part of. */
        parent_id: string | null;
        /** `null`: only its progress changed. */
        status: string | null;
        progress: number | null;
        /** An administrator is told of everybody's. */
        own: boolean;
      };
    }
  | { name: 'question'; data: { request_id: string } }
  | { name: 'job'; data: { id: string; state: string } }
  | { name: 'library' | 'settings' | 'replaced'; data: Record<string, never> };

const LONGEST_PAUSE_MS = 30_000;
/** The server sends a line every 25 s: a connection without any is dead. */
const SILENCE_MS = 60_000;
const CLOSED_WHEN_HIDDEN_MS = 60_000;
const NO_CONTENT = 204;

/** The events in the text read so far, and the beginning of the next one. */
export function parseEvents(text: string): { events: ServerEvent[]; rest: string } {
  const parts = text.split('\n\n');
  const rest = parts.pop() ?? '';
  const events: ServerEvent[] = [];
  for (const part of parts) {
    const fields = new Map(
      part.split('\n').map((line) => {
        const colon = line.indexOf(': ');
        return [line.slice(0, colon), line.slice(colon + 2)] as const;
      }),
    );
    const name = fields.get('event');
    if (name) {
      events.push({ name, data: JSON.parse(fields.get('data') ?? '{}') } as ServerEvent);
    }
  }
  return { events, rest };
}

interface Follower {
  onEvent: (event: ServerEvent) => void;
  /** `again`: something may have been missed. */
  onOpen: (again: boolean) => void;
  onClosed: () => void;
}

/**
 * Keeps one stream of events open while the page is seen: opened again after
 * 1, 2, 4 … 30 s, at once when the page is seen again or the network is back.
 * The answer ends it.
 */
export function followServer(follower: Follower): () => void {
  let current: AbortController | null = null;
  let attempts = 0;
  let opened = false;
  // the server wants no stream from here
  let refused = false;
  let retry: number | undefined;
  let hidden: number | undefined;

  const read = async (response: Response, silence: () => void) => {
    const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
    let text = '';
    for (;;) {
      const { done, value } = await reader.read();
      if (done) return;
      silence();
      attempts = 0;
      const { events, rest } = parseEvents(text + value);
      text = rest;
      for (const event of events) {
        // another page of this person took its place: until this one is used
        if (event.name === 'replaced') refused = true;
        else follower.onEvent(event);
      }
    }
  };

  const connect = async () => {
    window.clearTimeout(retry);
    if (current || refused) return;
    const mine = new AbortController();
    current = mine;
    let silent: number | undefined;
    const silence = () => {
      window.clearTimeout(silent);
      silent = window.setTimeout(() => mine.abort(), SILENCE_MS);
    };
    try {
      const response = await tmaStream('/events', mine.signal);
      if (response.status === NO_CONTENT || !response.body) {
        refused = true;
      } else {
        silence();
        follower.onOpen(opened);
        opened = true;
        await read(response, silence);
      }
    } catch (error) {
      if (error instanceof ApiError && [401, 403].includes(error.status)) refused = true;
    }
    window.clearTimeout(silent);
    if (current !== mine) return;
    current = null;
    follower.onClosed();
    if (refused) return;
    retry = window.setTimeout(connect, Math.min(1000 * 2 ** attempts, LONGEST_PAUSE_MS));
    attempts += 1;
  };

  const close = () => {
    window.clearTimeout(retry);
    const open = current;
    current = null;
    open?.abort();
    if (open) follower.onClosed();
  };

  const onVisibility = () => {
    window.clearTimeout(hidden);
    if (document.visibilityState === 'hidden') {
      hidden = window.setTimeout(close, CLOSED_WHEN_HIDDEN_MS);
      return;
    }
    refused = false;
    void connect();
  };
  const onOnline = () => void connect();

  document.addEventListener('visibilitychange', onVisibility);
  window.addEventListener('online', onOnline);
  void connect();
  return () => {
    document.removeEventListener('visibilitychange', onVisibility);
    window.removeEventListener('online', onOnline);
    window.clearTimeout(hidden);
    close();
  };
}
