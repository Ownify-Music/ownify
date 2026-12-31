import { describe, expect, it } from 'vitest';
import type { StatusCaption } from '../../extensions/types';
import { requestProgress } from './steps';

const statuses: Record<string, StatusCaption> = {
  looking: { label: 'x', tone: 'info' },
  asking: { label: 'x', tone: 'warn', step: 'looking' },
};
const progress = (status: string, source_type = 'link') =>
  requestProgress({ status, source_type }, ['looking'], statuses);

describe('the stages of a request', () => {
  it('stand between the queue and the import when a module adds some', () => {
    expect(progress('looking')).toEqual({
      steps: ['queued', 'looking', 'importing', 'processing_lyrics', 'completed'],
      current: 1,
    });
    expect(progress('asking')?.current).toBe(1);
    expect(progress('imported')?.current).toBe(2);
  });

  it('are the ones of the core for a library scan', () => {
    expect(progress('importing', 'library')).toEqual({
      steps: ['queued', 'importing', 'processing_lyrics', 'completed'],
      current: 1,
    });
  });

  it('are all done at the end, and none when the request stopped', () => {
    expect(progress('completed')?.current).toBe(5);
    expect(progress('completed_partial')?.current).toBe(5);
    expect(progress('failed')).toBeNull();
    expect(progress('nobody_knows')).toBeNull();
  });
});
