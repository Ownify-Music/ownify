import {
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type MouseEvent,
  type PointerEvent,
} from 'react';
import { useBackCloses } from './useBack';

const HOLD_MS = 450;
const HOLD_SLOP_PX = 10;

/** What a link becomes while things are chosen: props for its element. */
export interface ItemSelection {
  active: boolean;
  selected: boolean;
  props: {
    role?: 'checkbox';
    'aria-checked'?: boolean;
    onClick: (event: MouseEvent) => void;
    onKeyDown: (event: KeyboardEvent) => void;
    onPointerDown: (event: PointerEvent) => void;
    onPointerMove: (event: PointerEvent) => void;
    onPointerUp: () => void;
    onPointerCancel: () => void;
    onContextMenu: (event: MouseEvent) => void;
  };
}

/** The ids from one to another, in the order of the list. */
export function between(order: string[], from: string | null, to: string): string[] {
  const start = from === null ? -1 : order.indexOf(from);
  const end = order.indexOf(to);
  if (start < 0 || end < 0) return [to];
  return order.slice(Math.min(start, end), Math.max(start, end) + 1);
}

/**
 * Choosing several things of a list. Begins with `start()`, a long press, or a
 * click with Ctrl, Cmd or Shift; ends with `clear()`, Esc and "back". `ids`
 * are those chosen that the list still has.
 */
export function useSelection(order: string[]) {
  const [picked, setPicked] = useState<ReadonlySet<string> | null>(null);
  const last = useRef<string | null>(null);
  const hold = useRef<{ timer: number; x: number; y: number } | null>(null);
  // the click that ends a long press is no tap on the item
  const held = useRef(false);
  const active = picked !== null;

  const start = () => {
    last.current = null;
    setPicked(new Set());
  };
  const clear = () => setPicked(null);
  useBackCloses(active, clear);
  useEffect(() => {
    if (!active) return;
    const onKey = (event: globalThis.KeyboardEvent) => {
      // the Esc of a dialog above the page is not for the page
      if (event.key === 'Escape' && !document.querySelector('dialog[open]')) {
        setPicked(null);
      }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [active]);

  const toggle = (id: string) => {
    last.current = id;
    setPicked((before) => {
      const next = new Set(before);
      if (!next.delete(id)) next.add(id);
      return next;
    });
  };
  const addUpTo = (id: string) => {
    const range = between(order, last.current, id);
    last.current = id;
    setPicked((before) => new Set([...(before ?? []), ...range]));
  };
  const letGo = () => {
    if (hold.current) window.clearTimeout(hold.current.timer);
    hold.current = null;
  };
  useEffect(() => letGo, []);

  const item = (id: string): ItemSelection => {
    const selected = picked?.has(id) ?? false;
    return {
      active,
      selected,
      props: {
        ...(active && { role: 'checkbox' as const, 'aria-checked': selected }),
        onClick: (event) => {
          const ended = held.current;
          held.current = false;
          if (!ended && !active && !(event.ctrlKey || event.metaKey || event.shiftKey)) {
            return;
          }
          event.preventDefault();
          if (ended) return;
          if (event.shiftKey) addUpTo(id);
          else toggle(id);
        },
        onKeyDown: (event) => {
          if (!active || event.key !== ' ') return;
          event.preventDefault();
          toggle(id);
        },
        onPointerDown: (event) => {
          held.current = false;
          if (active || event.pointerType !== 'touch') return;
          letGo();
          const timer = window.setTimeout(() => {
            held.current = true;
            toggle(id);
          }, HOLD_MS);
          hold.current = { timer, x: event.clientX, y: event.clientY };
        },
        onPointerMove: (event) => {
          const from = hold.current;
          if (!from) return;
          const moved = Math.hypot(event.clientX - from.x, event.clientY - from.y);
          if (moved > HOLD_SLOP_PX) letGo();
        },
        onPointerUp: letGo,
        onPointerCancel: letGo,
        // the browser's own menu of a link comes with the same long press
        onContextMenu: (event) => {
          if (hold.current || held.current) event.preventDefault();
        },
      },
    };
  };

  return { active, ids: order.filter((id) => picked?.has(id)), start, clear, item };
}
