import type { TranslationEstimate } from '../api/types';
import type { Format } from './format';
import type { Translate } from './translator';

const ROUND_TO = 100;

/** What the translation of `tracks` is likely to take, in round numbers. */
export function estimateText(
  t: Translate,
  format: Format,
  { tokens, cost_usd: cost }: TranslationEstimate,
  tracks: number,
): string {
  const rounded = Math.max(
    Math.round((tokens * tracks) / ROUND_TO) * ROUND_TO,
    ROUND_TO,
  );
  const text = t('usage-estimate', { tokens: format.number(rounded) });
  return cost === null ? text : `${text} · ${format.money(cost * tracks)}`;
}
