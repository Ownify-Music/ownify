import { House, Library, ListMusic, Search, Settings } from 'lucide-react';
import type { NavItem } from '../extensions/types';

const BEFORE_EXTENSIONS: NavItem[] = [
  { to: '/', label: 'nav-home', icon: House, end: true },
  { to: '/library', label: 'nav-library', icon: Library },
  { to: '/search', label: 'nav-search', icon: Search },
  { to: '/queue', label: 'nav-queue', icon: ListMusic },
];
const AFTER_EXTENSIONS: NavItem[] = [
  { to: '/settings', label: 'nav-settings', icon: Settings },
];

/** The most items the bottom bar holds; with more, the last place is "More". */
const BAR_PLACES = 5;

export function navigationItems(extensions: NavItem[]): NavItem[] {
  return [...BEFORE_EXTENSIONS, ...extensions, ...AFTER_EXTENSIONS];
}

/** A track's page: its album is one level up. */
const TRACK_OF_ALBUM = /^(\/library\/album\/[^/]+)\/track\//;

/** How many items the bottom bar shows itself; the rest are behind "More". */
export function placesInBar(count: number): number {
  return count > BAR_PLACES ? BAR_PLACES - 1 : count;
}

/** Whether the page at `pathname` belongs to the item: its own or a sub-page. */
export function isActive(item: NavItem, pathname: string): boolean {
  if (item.end) return pathname === item.to;
  return pathname === item.to || pathname.startsWith(`${item.to}/`);
}

/**
 * Where "back" leads from a page opened by a link, without a page before it;
 * `null` for a page of the navigation, which has no way back.
 */
export function parentOf(pathname: string, items: NavItem[]): string | null {
  if (items.some((item) => item.to === pathname)) return null;
  const album = TRACK_OF_ALBUM.exec(pathname)?.[1];
  if (album) return album;
  const owner = items.find((item) => !item.end && isActive(item, pathname));
  return owner?.to ?? '/';
}
