import { expect, it } from 'vitest';
import { coverSrcSet } from './client';

it('offers a cover in every size the server keeps', () => {
  expect(coverSrcSet('al-1/x').split(', ')).toEqual([
    '/api/v1/tma/cover-art?id=al-1%2Fx&size=150 150w',
    '/api/v1/tma/cover-art?id=al-1%2Fx&size=300 300w',
    '/api/v1/tma/cover-art?id=al-1%2Fx&size=600 600w',
    '/api/v1/tma/cover-art?id=al-1%2Fx&size=1200 1200w',
  ]);
});
