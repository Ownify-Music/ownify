import { useState } from 'react';
import { useBackCloses } from './useBack';

export interface Draft<T> {
  /** What is typed now; `null` while nothing is edited. */
  draft: T | null;
  /** The question whether to give the text up is open. */
  leaving: boolean;
  open: (draft: T) => void;
  change: (change: Partial<T>) => void;
  close: () => void;
  leave: (then?: () => void) => void;
  discard: () => void;
  stay: () => void;
}

/**
 * Something being typed in an editor within the page. Typed text is given up
 * only on purpose: `leave` asks first (`DiscardDialog`) and then does what was
 * wanted instead. `changed` tells whether anything would be lost.
 */
export function useDraft<T>(changed: (now: T, opened: T) => boolean): Draft<T> {
  const [state, setState] = useState<{ now: T; opened: T } | null>(null);
  const [leaving, setLeaving] = useState<{ then?: () => void } | null>(null);

  const close = () => {
    setState(null);
    setLeaving(null);
  };
  const leave = (then?: () => void) => {
    if (state && changed(state.now, state.opened)) {
      setLeaving({ then });
      return;
    }
    close();
    then?.();
  };
  useBackCloses(state !== null, () => leave());

  return {
    draft: state?.now ?? null,
    leaving: leaving !== null,
    open: (draft: T) => setState({ now: draft, opened: draft }),
    change: (change: Partial<T>) =>
      setState((old) => old && { ...old, now: { ...old.now, ...change } }),
    close,
    leave,
    discard: () => {
      close();
      leaving?.then?.();
    },
    stay: () => setLeaving(null),
  };
}
