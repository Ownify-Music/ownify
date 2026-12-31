import { expect, test } from 'vitest';
import { artistOptions, chosenOption, NEW_TERM, termChanged } from './glossary';

test('artists with terms come first, every artist once', () => {
  const options = artistOptions(
    [{ key: 'kino', name: 'Kino', terms: 2 }],
    [{ name: 'Air' }, { name: 'KINO' }, { name: 'Moby' }],
    'Moby',
    (terms) => `${terms}`,
  );
  expect(options.map((option) => option.label)).toEqual(['Kino', 'Moby', 'Air']);
  expect(options[0].caption).toBe('2');
  expect(chosenOption(options, 'kino')).toBe('Kino');
  expect(chosenOption(options, 'Nobody')).toBeNull();
  expect(artistOptions([], [], '', String)).toEqual([]);
});

test('an untouched form is given up without a question', () => {
  expect(termChanged(NEW_TERM, { ...NEW_TERM })).toBe(false);
  expect(termChanged({ ...NEW_TERM, note: 'x' }, NEW_TERM)).toBe(true);
});
