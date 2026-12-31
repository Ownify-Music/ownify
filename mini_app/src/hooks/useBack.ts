import { backButton } from '@telegram-apps/sdk-react';
import { createContext, useContext, useEffect, useRef, useSyncExternalStore } from 'react';

/** What closes first on "back": the sheets on the screen, newest last. */
const overlays: (() => void)[] = [];
const listeners = new Set<() => void>();

function changed(): void {
  listeners.forEach((listener) => listener());
}

/** While `open`, "back" calls `close` instead of leaving the page. */
export function useBackCloses(open: boolean, close: () => void): void {
  const latest = useRef(close);
  latest.current = close;
  useEffect(() => {
    if (!open) return;
    const entry = () => latest.current();
    overlays.push(entry);
    changed();
    return () => {
      overlays.splice(overlays.indexOf(entry), 1);
      changed();
    };
  }, [open]);
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

// one tap of an impatient user must not leave two pages
const REPEAT_MS = 500;

/**
 * Telegram's own back button, the only owner of it: closes the newest sheet,
 * else calls `goBack` (`null` on a page of the navigation).
 */
export function useTelegramBackButton(goBack: (() => void) | null): void {
  const sheets = useSyncExternalStore(subscribe, () => overlays.length);
  const latest = useRef(goBack);
  latest.current = goBack;
  const visible = goBack !== null || sheets > 0;

  useEffect(() => {
    if (!visible || !backButton.isSupported()) return;
    try {
      backButton.show();
    } catch {
      return;
    }
    let last = 0;
    const off = backButton.onClick(() => {
      if (Date.now() - last < REPEAT_MS) return;
      last = Date.now();
      const closeSheet = overlays.at(-1);
      if (closeSheet) closeSheet();
      else latest.current?.();
    });
    return () => {
      off?.();
      try {
        backButton.hide();
      } catch {
        // the client went away
      }
    };
  }, [visible]);
}

/**
 * The back link of a page's header: a function outside Telegram, `null` where
 * Telegram draws the button or there is nowhere to go back to.
 */
export const BackLinkContext = createContext<(() => void) | null>(null);

export function useBackLink(): (() => void) | null {
  return useContext(BackLinkContext);
}
