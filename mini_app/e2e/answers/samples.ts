/** Names and times the made-up answers share. */
const HOUR = 3_600_000;

export const ago = (hours: number) => new Date(Date.now() - hours * HOUR).toISOString();

export const LONG = 'The Rise and Fall of a Very Long Album Title and the Words That Follow It';

export const LYRICS = [
  'translated', 'untranslated', 'failed', 'instrumental', 'not_found',
  'translated_low_quality', 'pending',
]; // prettier-ignore

export const TITLES = ['Airbag', LONG, 'Перемен', '風をあつめて', 'أنت عمري', 'Zeit', 'Ψ'];
