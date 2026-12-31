import { Radar } from 'lucide-react';
import { describe, expect, it } from 'vitest';
import { isActive, navigationItems, parentOf, placesInBar } from './places';

const core = navigationItems([]);
const withModule = navigationItems([{ to: '/radar', label: 'x', icon: Radar }]);

describe('navigation', () => {
  it('puts a module between Queue and Settings', () => {
    expect(withModule.map((item) => item.to)).toEqual([
      '/',
      '/library',
      '/search',
      '/queue',
      '/radar',
      '/settings',
    ]);
  });

  it('gives the fifth place of the bar to More only when it is needed', () => {
    expect(placesInBar(core.length)).toBe(5);
    expect(placesInBar(withModule.length)).toBe(4);
  });

  it('keeps an item active on its sub-pages', () => {
    const active = (path: string) =>
      core.filter((item) => isActive(item, path)).map((item) => item.to);
    expect(active('/')).toEqual(['/']);
    expect(active('/library/album/a1')).toEqual(['/library']);
    expect(active('/queue/history')).toEqual(['/queue']);
    expect(active('/librarian')).toEqual([]);
  });

  it('knows where back leads without a page before', () => {
    expect(parentOf('/library', core)).toBeNull();
    expect(parentOf('/library/artist/r', core)).toBe('/library');
    expect(parentOf('/library/album/a%201/track/t', core)).toBe('/library/album/a%201');
    expect(parentOf('/queue/1', core)).toBe('/queue');
    expect(parentOf('/nowhere', core)).toBe('/');
  });
});
