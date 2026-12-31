import { describe, expect, it } from 'vitest';
import { ownsPath } from './paths';

const routes = [
  { path: 'demo', module: 'demo' },
  { path: '/tools/:id', module: 'demo' },
  { path: 'other', module: 'other' },
  { path: ':anything', module: 'greedy' },
];
const own = (path: string, name = 'demo') => ownsPath(routes, name, path);

describe('the page a container asks to open', () => {
  it('is one of its own', () => {
    expect(['/demo', '/demo?job=1', '/demo/list#a', '/tools/7'].map((p) => own(p))).toEqual(
      [true, true, true, true],
    );
  });

  it('is never a page of somebody else', () => {
    for (const path of [
      '/', '/other', '/demonstration', '/settings', '/demo/../settings',
      '//demo', 'https://demo', '/\\demo', 'demo', '',
    ]) {
      expect(own(path), path).toBe(false);
    }
    expect(own('/settings', 'greedy')).toBe(false);
    expect(own('/demo', 'other')).toBe(false);
  });
});
