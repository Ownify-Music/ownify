import { expect, it } from 'vitest';
import type { ServerEvent } from '../api/events';
import { concerns } from './liveQueries';

const request = (status: string | null): ServerEvent => ({
  name: 'request',
  data: { id: 'a', parent_id: 'list', status, progress: null, own: true },
});

it('reads a request, its playlist and the queue again', () => {
  for (const key of [['queue'], ['queue', 'everyone'], ['request', 'a'], ['request', 'list', 'parts']]) {
    expect(concerns(request(null), key)).toBe(true);
  }
  expect(concerns(request(null), ['request', 'b'])).toBe(false);
  expect(concerns(request('failed'), ['albums'])).toBe(false);
});

it('leaves the history alone while only the progress changes', () => {
  expect(concerns(request(null), ['history', 'recent', 3])).toBe(false);
  expect(concerns(request('completed'), ['history', 'recent', 3])).toBe(true);
});

it('knows the job by what was read of it', () => {
  const job: ServerEvent = { name: 'job', data: { id: 'j', state: 'done' } };
  expect(concerns(job, ['extension-job', 'x', 'y', null], 'j')).toBe(true);
  expect(concerns(job, ['extension-job', 'x', 'y', null], 'k')).toBe(false);
});

it('tells the library from the settings', () => {
  expect(concerns({ name: 'library', data: {} }, ['album', '1'])).toBe(true);
  expect(concerns({ name: 'library', data: {} }, ['settings'])).toBe(false);
  expect(concerns({ name: 'settings', data: {} }, ['server-settings'])).toBe(true);
});
