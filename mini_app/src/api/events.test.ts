import { expect, it } from 'vitest';
import { parseEvents } from './events';

const LINE = 'event: question\ndata: {"request_id":"a"}\n\n';

it('reads whole events and keeps what is not complete', () => {
  const { events, rest } = parseEvents(`:\n\n${LINE}event: library\nda`);
  expect(events).toEqual([{ name: 'question', data: { request_id: 'a' } }]);
  expect(parseEvents(`${rest}ta: {}\n\n`)).toEqual({
    events: [{ name: 'library', data: {} }],
    rest: '',
  });
});
