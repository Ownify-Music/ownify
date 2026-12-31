import { describe, expect, it } from 'vitest';
import { numbersFor } from './LimitSelect';

describe('the numbers of a limit', () => {
  it('begins with no limit and has the one that is set', () => {
    expect(numbersFor('active_requests', null)).toEqual([0, 1, 2, 3, 5, 10, 20]);
    expect(numbersFor('active_requests', 7)).toEqual([0, 1, 2, 3, 5, 7, 10, 20]);
  });

  it('keeps an amount of dollars that is set', () => {
    expect(numbersFor('llm_daily_budget_usd', 0.5)).toEqual([0, 0.5, 1, 2, 5, 10, 20, 50]);
  });
});
