import { createContext, useContext, useEffect, useRef, useSyncExternalStore } from 'react';
import { hasBackButton, showBackButton } from '../surroundings/backButton';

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
 * The back button drawn around the app, the only owner of it: closes the newest sheet,
 * else calls `goBack` (`null` on a page of the navigation).
 */
export function useBackButton(goBack: (() => void) | null): void {
  const sheets = useSyncExternalStore(subscribe, () => overlays.length);
  const latest = useRef(goBack);
  latest.current = goBack;
  const visible = goBack !== null || sheets > 0;

  useEffect(() => {
    if (!visible || !hasBackButton()) return;
    let last = 0;
    return showBackButton(() => {
      if (Date.now() - last < REPEAT_MS) return;
      last = Date.now();
      const closeSheet = overlays.at(-1);
      if (closeSheet) closeSheet();
      else latest.current?.();
    });
  }, [visible]);
}

const MOUSE_BACK = 3;
const MOUSE_FORWARD = 4;

/**
 * The side buttons of a mouse. "Back" closes the newest sheet, else calls
 * `goBack`; "forward" does nothing under a sheet. The browser must not go a
 * step of its own besides.
 */
export function useMouseHistory(goBack: () => void, goForward: () => void): void {
  const latest = useRef({ goBack, goForward });
  latest.current = { goBack, goForward };

  useEffect(() => {
    const isSideButton = (event: MouseEvent) =>
      event.button === MOUSE_BACK || event.button === MOUSE_FORWARD;
    const prevent = (event: MouseEvent) => {
      if (isSideButton(event)) event.preventDefault();
    };
    const release = (event: MouseEvent) => {
      if (!isSideButton(event)) return;
      event.preventDefault();
      const closeSheet = overlays.at(-1);
      if (event.button === MOUSE_BACK) (closeSheet ?? latest.current.goBack)();
      else if (!closeSheet) latest.current.goForward();
    };
    window.addEventListener('mousedown', prevent);
    window.addEventListener('mouseup', release);
    window.addEventListener('auxclick', prevent);
    return () => {
      window.removeEventListener('mousedown', prevent);
      window.removeEventListener('mouseup', release);
      window.removeEventListener('auxclick', prevent);
    };
  }, []);
}

/**
 * The back link of a page's header: a function where nothing around the app
 * draws the button, `null` where it is drawn or there is nowhere to go back to.
 */
export const BackLinkContext = createContext<(() => void) | null>(null);

export function useBackLink(): (() => void) | null {
  return useContext(BackLinkContext);
}
