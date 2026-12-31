import { describe, expect, it } from 'vitest';
import { estimateText } from './estimate';
import { createFormat } from './format';
import type { Translate } from './translator';

const t = ((id: string, args?: { tokens?: string }) =>
  `${id} ${args?.tokens}`) as unknown as Translate;

describe('what a translation is likely to take', () => {
  const estimate = { calls: 1.2, tokens: 1234, cost_usd: 0.0061 };
  const format = createFormat('en');

  it('counts for all the tracks and rounds', () => {
    expect(estimateText(t, format, estimate, 10)).toBe('usage-estimate 12,300 · $0.06');
  });

  it('names no cost without prices', () => {
    const free = { ...estimate, tokens: 3, cost_usd: null };
    expect(estimateText(t, format, free, 1)).toBe('usage-estimate 100');
  });
});
