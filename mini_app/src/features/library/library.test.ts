import { describe, expect, it } from 'vitest';
import type { TmaAlbumList, TmaArtist } from '../../api/types';
import { byInitial, initialOf } from './ArtistsPage';
import { dominantColour } from './coverTint';
import { nextOffset, uniqueAlbums } from './hooks';

const page = (from: number, count = 30) =>
  ({
    items: Array.from({ length: count }, (_, index) => ({ id: `a${from + index}` })),
    offset: from,
    size: 30,
  }) as unknown as TmaAlbumList;

describe('pages of albums', () => {
  it('go on while a full page brings something new', () => {
    expect(nextOffset([page(0)])).toBe(30);
    expect(nextOffset([page(0), page(30)])).toBe(60);
    expect(nextOffset([page(0), page(30, 7)])).toBeUndefined();
    // "random" repeats the whole library at last
    expect(nextOffset([page(0), page(0)])).toBeUndefined();
  });

  it('show an album once', () => {
    expect(uniqueAlbums([page(0), page(15)])).toHaveLength(45);
  });
});

describe('artists by letter', () => {
  it('knows the letters of every script', () => {
    expect(['Émilie', 'йорш', 'björk', '45', '…', 'はっぴい', ''].map(initialOf)).toEqual([
      'E',
      'Й',
      'B',
      '#',
      '#',
      'は',
      '#',
    ]);
  });

  it('keeps the order of the list', () => {
    const artists = ['ABBA', 'Air', 'Can'].map((name) => ({ name }) as TmaArtist);
    expect(byInitial(artists).map(([letter, list]) => [letter, list.length])).toEqual([
      ['A', 2],
      ['C', 1],
    ]);
  });
});

describe('the colour of a cover', () => {
  it('is the one of its coloured pixels', () => {
    const grey = [90, 90, 90, 255];
    expect(dominantColour([...grey, 200, 40, 40, 255, ...grey])).toBe('#c82828');
    expect(dominantColour(grey)).toBeNull();
  });
});
