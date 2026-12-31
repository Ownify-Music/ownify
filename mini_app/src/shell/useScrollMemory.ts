import { useLayoutEffect, type RefObject } from 'react';
import { useLocation, useNavigationType } from 'react-router-dom';

const positions = new Map<string, number>();

/**
 * Returning to a page shows it where it was left; a new page starts at its
 * top. The app scrolls inside its frame, so the browser does not do this.
 */
export function useScrollMemory(area: RefObject<HTMLElement | null>): void {
  const { key, pathname } = useLocation();
  const returned = useNavigationType() === 'POP';

  useLayoutEffect(() => {
    const element = area.current;
    if (!element) return;
    element.scrollTop = returned ? (positions.get(key) ?? 0) : 0;
    const remember = () => positions.set(key, element.scrollTop);
    element.addEventListener('scroll', remember, { passive: true });
    return () => element.removeEventListener('scroll', remember);
    // a new query of the same page keeps the position
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [area, pathname]);
}
