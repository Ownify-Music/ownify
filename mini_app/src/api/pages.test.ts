import { expect, it } from 'vitest';
import { itemsOnce } from './pages';

it('a list that moved between two pages shows every item once', () => {
  const item = (id: string, status = 'done') => ({ id, status });
  const pages = [
    { items: [item('c'), item('b', 'running')] },
    // a new one at the top moved the rest by one
    { items: [item('b'), item('a')] },
  ];
  expect(itemsOnce(pages, ({ id }) => id)).toEqual([item('c'), item('b'), item('a')]);
  expect(itemsOnce(undefined, String)).toEqual([]);
});
