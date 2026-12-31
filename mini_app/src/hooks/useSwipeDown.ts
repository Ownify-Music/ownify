import { useEffect, useRef, type RefObject } from 'react';
import { swipesCloseTheApp } from '../surroundings/telegram';

/** Less is a finger that only touched. */
const START_PX = 3;
const QUICK_PX_PER_MS = 0.5;
/** A quick movement shorter than this was not meant. */
const QUICK_MIN_PX = 24;
/** The speed is that of the end of the movement. */
const SPEED_MS = 100;
const SETTLE_MS = 150;

interface Point {
  y: number;
  at: number;
}

/** Whether the finger left the sheet so that it closes. */
export function closesSheet(distance: number, height: number, speed: number): boolean {
  if (distance > height / 3) return true;
  return distance > QUICK_MIN_PX && speed > QUICK_PX_PER_MS;
}

/** How fast the finger went at the end, in pixels a millisecond. */
export function lastSpeed(points: Point[], now: number): number {
  const recent = points.filter((point) => now - point.at <= SPEED_MS);
  const [first, last] = [recent[0], recent.at(-1)];
  if (!first || !last || now === first.at) return 0;
  return (last.y - first.y) / (now - first.at);
}

/** Everything between the touched place and the sheet is scrolled to its start. */
function atTheTop(target: Element, sheet: Element): boolean {
  for (let at: Element | null = target; at && at !== sheet; at = at.parentElement) {
    if (at.scrollTop > 0) return false;
  }
  return true;
}

/**
 * A bottom sheet follows a finger that moves down and closes past a third of
 * its height or with a quick movement. Only while `handle` is on the screen:
 * a dialog in the middle has none.
 */
export function useSwipeDown(
  open: boolean,
  sheet: RefObject<HTMLElement | null>,
  handle: RefObject<HTMLElement | null>,
  close: () => void,
): void {
  const latest = useRef(close);
  latest.current = close;

  useEffect(() => {
    const element = sheet.current;
    if (!open || !element || swipesCloseTheApp()) return;
    const still = window.matchMedia('(prefers-reduced-motion: reduce)');
    // where the finger came down; `null` when the movement is not for the sheet
    let start: { x: number; y: number } | null = null;
    let points: Point[] = [];
    let dragging = false;
    let closing: ReturnType<typeof setTimeout> | undefined;

    const place = (distance: number, animated: boolean) => {
      if (still.matches) return;
      element.style.transition = animated ? `transform ${SETTLE_MS}ms ease-out` : 'none';
      element.style.transform = distance ? `translateY(${distance}px)` : '';
    };
    const settle = () => {
      if (dragging) place(0, true);
      start = null;
      dragging = false;
    };

    const onStart = (event: TouchEvent) => {
      const [touch] = event.touches;
      if (event.touches.length > 1 || !touch || closing) return settle();
      const target = event.target as Element;
      const mine =
        // a sheet over this one, the page behind and what is dragged itself
        target.closest('dialog') === element &&
        touch.clientY >= element.getBoundingClientRect().top &&
        !target.closest('textarea, input[type="range"]') &&
        (handle.current?.offsetHeight ?? 0) > 0 &&
        atTheTop(target, element);
      start = mine ? { x: touch.clientX, y: touch.clientY } : null;
      points = [];
    };
    const onMove = (event: TouchEvent) => {
      const [touch] = event.touches;
      if (!start || !touch) return;
      const down = touch.clientY - start.y;
      const aside = Math.abs(touch.clientX - start.x);
      if (!dragging) {
        if (Math.max(Math.abs(down), aside) < START_PX) return;
        if (down <= aside || !event.cancelable) {
          start = null; // it scrolls
          return;
        }
        dragging = true;
      }
      event.preventDefault();
      points.push({ y: touch.clientY, at: event.timeStamp });
      place(Math.max(down, 0), false);
    };
    const onEnd = (event: TouchEvent) => {
      if (!start || !dragging) return settle();
      const distance = (points.at(-1)?.y ?? start.y) - start.y;
      const height = element.offsetHeight;
      if (!closesSheet(distance, height, lastSpeed(points, event.timeStamp))) return settle();
      start = null;
      dragging = false;
      place(height, true);
      closing = setTimeout(
        () => {
          closing = undefined;
          latest.current();
          // whoever shows it may want it open
          place(0, true);
        },
        still.matches ? 0 : SETTLE_MS,
      );
    };

    // React listens passively, and a passive listener cannot stop the scroll
    element.addEventListener('touchstart', onStart, { passive: true });
    element.addEventListener('touchmove', onMove, { passive: false });
    element.addEventListener('touchend', onEnd);
    element.addEventListener('touchcancel', settle);
    return () => {
      clearTimeout(closing);
      element.removeEventListener('touchstart', onStart);
      element.removeEventListener('touchmove', onMove);
      element.removeEventListener('touchend', onEnd);
      element.removeEventListener('touchcancel', settle);
    };
  }, [open, sheet, handle]);
}
