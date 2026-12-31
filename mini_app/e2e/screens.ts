import type { Page } from '@playwright/test';
import type { Answers, CoreData, Situation } from './answers';

/** One picture of the pass. */
export interface Screen {
  name: string;
  path: string;
  /** What differs from the ordinary server. */
  situation?: Partial<Situation>;
  /** Steps after the page is there: open a sheet, type a search. */
  prepare?: (page: Page) => Promise<void>;
  /** It exists only there; the others follow the pass. */
  surroundings?: 'telegram' | 'browser';
  /** The picture shows something being loaded. */
  loading?: boolean;
}

/**
 * What `extensions/<name>/tests/mini_app/screens.ts` exports. That file may
 * import types only: it lies outside this package.
 */
export interface ModuleScreens {
  screens: Screen[];
  /** The answers of the module's own; `core` are those it may extend. */
  answers: (situation: Situation, core: Answers, make: CoreData) => Answers;
}

export const CORE_SCREENS: Screen[] = [
  { name: 'home', path: '/' },
  { name: 'home-empty', path: '/', situation: { library: 'empty' } },
  { name: 'home-down', path: '/', situation: { library: 'down' } },
  { name: 'albums', path: '/library' },
  { name: 'albums-genre', path: '/library?genre=Post-Punk&quality=lossy' },
  { name: 'albums-empty', path: '/library', situation: { library: 'empty' } },
  { name: 'albums-down', path: '/library', situation: { library: 'down' } },
  {
    name: 'albums-selected',
    path: '/library',
    prepare: async (page) => {
      await page.locator('main button:has(svg.lucide-list-checks)').click();
      await page.locator('main [role=checkbox]').nth(0).click();
      await page.locator('main [role=checkbox]').nth(2).click({ modifiers: ['Shift'] });
    },
  },
  {
    name: 'deletion',
    path: '/library',
    prepare: async (page) => {
      await page.locator('main button:has(svg.lucide-list-checks)').click();
      await page.locator('main [role=checkbox]').first().click();
      await page.locator('main [role=toolbar] button').last().click();
      await page.locator('dialog .bg-bad').waitFor();
      await page.locator('dialog .skeleton').first().waitFor({ state: 'detached' });
    },
  },
  {
    name: 'deletion-refused',
    path: '/library/album/al-2/track/s-1',
    situation: { deletion: 'refused' },
    prepare: async (page) => {
      await page.locator('main header button:has(svg.lucide-ellipsis)').click();
      await page.locator('dialog button:has(svg.lucide-trash-2)').click();
      await page.locator('dialog [role=alert]').waitFor();
    },
  },
  { name: 'import', path: '/library/import' },
  { name: 'silence', path: '/library/silence' },
  { name: 'silence-none', path: '/library/silence', situation: { library: 'empty' } },
  {
    name: 'silence-question',
    path: '/library/silence',
    prepare: async (page) => {
      await page.locator('main button:has(svg.lucide-scissors)').first().click();
      await page.locator('dialog').waitFor();
    },
  },
  { name: 'import-new', path: '/library/import', situation: { inbox: 'new' } },
  { name: 'import-running', path: '/library/import', situation: { inbox: 'running' } },
  { name: 'artists', path: '/library/artists' },
  { name: 'album', path: '/library/album/al-2' },
  {
    name: 'album-actions',
    path: '/library/album/al-2',
    prepare: async (page) => {
      await page.locator('main header button:has(svg.lucide-ellipsis)').click();
    },
  },
  {
    name: 'album-tracks-selected',
    path: '/library/album/al-2',
    prepare: async (page) => {
      await page.locator('main button:has(svg.lucide-list-checks)').click();
      await page.locator('main [role=checkbox]').nth(1).click();
    },
  },
  {
    name: 'remote-running',
    path: '/library/album/al-2',
    situation: { containers: 'one' },
    prepare: async (page) => {
      await page.locator('main button:has(svg.lucide-radar)').click();
      await page.getByRole('progressbar').waitFor();
    },
  },
  {
    name: 'remote-actions',
    path: '/queue/r-done',
    situation: { containers: 'many' },
    prepare: async (page) => {
      await page.locator('main button:has(svg.lucide-puzzle)').click();
    },
  },
  { name: 'track', path: '/library/album/al-2/track/s-1' },
  {
    name: 'track-lyrics',
    path: '/library/album/al-2/track/s-1',
    prepare: async (page) => {
      const card = page.locator('main section').nth(1);
      await card.getByRole('button').last().click();
      await card.evaluate((section) => section.scrollIntoView());
    },
  },
  {
    name: 'track-line-editor',
    path: '/library/album/al-2/track/s-1',
    situation: { edited: true },
    prepare: async (page) => {
      const card = page.locator('main section').nth(1);
      await card.locator('ol button').nth(1).click();
      await card.locator('textarea').last().fill('');
      await card.evaluate((section) => section.scrollIntoView());
    },
  },
  {
    name: 'track-line-discard',
    path: '/library/album/al-2/track/s-1',
    prepare: async (page) => {
      const card = page.locator('main section').nth(1);
      await card.locator('ol button').first().click();
      await card.locator('textarea').first().fill('Another text');
      await page.keyboard.press('Escape');
      await page.locator('dialog').waitFor();
    },
  },
  {
    name: 'track-similar',
    path: '/library/album/al-2/track/s-1',
    prepare: (page) =>
      page
        .locator('main section')
        .last()
        .evaluate((section) => section.scrollIntoView({ block: 'end' })),
  },
  {
    name: 'track-similar-reading',
    path: '/library/album/al-2/track/s-1',
    situation: { track: 'unknown', similar: 'pending' },
    loading: true,
    prepare: (page) =>
      page
        .locator('main ul')
        .last()
        .evaluate((rail) => rail.scrollIntoView({ block: 'end' })),
  },
  {
    name: 'track-trim',
    path: '/library/album/al-2/track/s-1',
    prepare: async (page) => {
      const card = page.locator('main section').nth(2);
      await card.getByRole('button').last().click();
      await card.getByRole('slider').first().waitFor();
      await card.getByRole('slider').first().press('PageUp');
      await card.evaluate((section) => section.scrollIntoView({ block: 'end' }));
    },
  },
  {
    name: 'track-trim-question',
    path: '/library/album/al-2/track/s-1',
    prepare: async (page) => {
      const card = page.locator('main section').nth(2);
      await card.getByRole('button').last().click();
      await card.getByRole('slider').first().waitFor();
      await card.locator('button:has(svg.lucide-scissors)').click();
      await page.locator('dialog').waitFor();
    },
  },
  {
    name: 'track-sing-card',
    path: '/library/album/al-2/track/s-1',
    prepare: (page) =>
      page
        .locator('main section')
        .nth(3)
        .evaluate((section) => section.scrollIntoView({ block: 'end' })),
  },
  {
    name: 'track-sing-remove',
    path: '/library/album/al-2/track/s-1',
    prepare: async (page) => {
      const card = page.locator('main section').nth(3);
      await card.getByRole('button').first().click();
      await page.locator('dialog button:has(svg.lucide-trash-2)').last().click();
      await page.locator('dialog p').last().waitFor();
    },
  },
  {
    name: 'track-sing',
    path: '/library/album/al-2/track/s-1/sing',
    prepare: async (page) => {
      // the third line, some words into it
      await page.locator('main ol button').nth(1).click();
      await page.getByRole('slider').press('ArrowRight');
      await page.locator('main li[aria-current]').waitFor();
    },
  },
  {
    name: 'track-instrumental',
    path: '/library/album/al-2/track/s-1',
    situation: { lyrics: 'instrumental' },
  },
  {
    name: 'track-no-lyrics',
    path: '/library/album/al-2/track/s-1',
    situation: { lyrics: 'not_found' },
  },
  {
    name: 'track-actions',
    path: '/library/album/al-2/track/s-1',
    situation: { containers: 'one' },
  },
  {
    name: 'track-pending',
    path: '/library/album/al-2/track/s-1',
    situation: { track: 'pending' },
  },
  {
    name: 'track-unknown',
    path: '/library/album/al-2/track/s-1',
    situation: { track: 'unknown' },
  },
  { name: 'artist', path: '/library/artist/ar-1' },
  {
    name: 'artist-biography',
    path: '/library/artist/ar-1',
    prepare: async (page) => {
      await page.locator('section:has(a[href*="wikipedia"]) button').first().click();
    },
  },
  {
    name: 'artist-pending',
    path: '/library/artist/ar-1',
    situation: { artist: 'pending' },
    loading: true,
  },
  {
    name: 'artist-unknown',
    path: '/library/artist/ar-1',
    situation: { artist: 'unknown' },
  },
  { name: 'search', path: '/search' },
  { name: 'search-results', path: '/search?q=kid&all=1' },
  { name: 'queue', path: '/queue' },
  { name: 'queue-empty', path: '/queue', situation: { library: 'empty' } },
  {
    name: 'album-share',
    path: '/library/album/al-2',
    prepare: async (page) => {
      await page.locator('main header button:has(svg.lucide-ellipsis)').click();
      await page.locator('dialog button:has(svg.lucide-share-2)').click();
      await page.locator('dialog button:has(svg.lucide-copy)').waitFor();
    },
  },
  { name: 'queue-everyone', path: '/queue/everyone' },
  { name: 'history', path: '/queue/history' },
  { name: 'request', path: '/queue/r-lyrics' },
  {
    name: 'request-track',
    path: '/queue/r-done',
    prepare: async (page) => {
      await page.locator('main ol button[aria-expanded]').nth(1).click();
    },
  },
  { name: 'request-deleted', path: '/queue/r-gone' },
  { name: 'request-failed', path: '/queue/r-failed' },
  { name: 'settings', path: '/settings' },
  { name: 'settings-locked', path: '/settings', situation: { translationOff: true } },
  {
    name: 'library-format',
    path: '/library',
    prepare: async (page) => {
      await page.getByRole('combobox').last().click();
    },
  },
  {
    name: 'settings-remote',
    path: '/settings',
    situation: { containers: 'many' },
    prepare: async (page) => {
      const group = page.locator('section', { hasText: 'Donaudampfschifffahrt' });
      await group.evaluate((section) => section.scrollIntoView());
    },
  },
  {
    name: 'settings-notifications',
    path: '/settings',
    prepare: async (page) => {
      const row = page.getByRole('combobox').last();
      await row.evaluate((list) =>
        list.closest('section')!.scrollIntoView({ block: 'end' }),
      );
    },
  },
  { name: 'home-disk-low', path: '/', situation: { diskLow: true } },
  {
    name: 'settings-storage',
    path: '/settings?show=storage',
    situation: { diskLow: true },
  },
  {
    name: 'settings-clean-up',
    path: '/settings?show=storage',
    prepare: async (page) => {
      const group = page.locator('section').filter({ has: page.getByRole('progressbar') });
      await group.getByRole('button').last().click();
      await page.getByRole('dialog').waitFor();
    },
  },
  {
    name: 'settings-language',
    path: '/settings',
    prepare: async (page) => {
      await page.locator('main section button').first().click();
    },
  },
  { name: 'people', path: '/settings/people' },
  {
    name: 'people-invitation',
    path: '/settings/people',
    prepare: async (page) => {
      await page.locator('main button:has(svg.lucide-user-plus)').click();
      await page.getByRole('dialog').waitFor();
    },
  },
  {
    name: 'people-remove',
    path: '/settings/people',
    prepare: async (page) => {
      await page.locator('main button:not(:has(svg))').nth(2).click();
      await page.getByRole('dialog').waitFor();
    },
  },
  {
    name: 'people-limits',
    path: '/settings/people',
    prepare: async (page) => {
      await page.locator('main button:not(:has(svg))').nth(1).click();
      await page.getByRole('dialog').waitFor();
    },
  },
  { name: 'devices', path: '/settings/devices' },
  { name: 'devices-browser', path: '/settings/devices', surroundings: 'browser' },
  {
    name: 'devices-code',
    path: '/settings/devices',
    surroundings: 'telegram',
    prepare: async (page) => {
      await page.locator('main button:has(svg.lucide-plus)').click();
      await page.locator('dialog button:has(svg.lucide-copy)').waitFor();
    },
  },
  {
    name: 'devices-end',
    path: '/settings/devices',
    prepare: async (page) => {
      await page.locator('main button').last().click();
      await page.getByRole('dialog').waitFor();
    },
  },
  {
    name: 'settings-browser',
    path: '/settings',
    surroundings: 'browser',
  },
  {
    name: 'sign-in',
    path: '/library',
    surroundings: 'browser',
    situation: { signedOut: true },
    prepare: (page) => page.locator('form input').waitFor(),
  },
  {
    name: 'sign-in-refused',
    path: '/library',
    surroundings: 'browser',
    situation: { signedOut: true },
    prepare: async (page) => {
      await page.locator('form input').fill('abcd-efgh');
      await page.locator('form button').click();
      await page.getByRole('alert').waitFor();
    },
  },
  { name: 'settings-server', path: '/settings/server' },
  {
    name: 'settings-usage',
    path: '/settings',
    prepare: async (page) => {
      const group = page.locator('section').filter({ hasText: 'a-model-with-a-long' });
      await group.evaluate((section) => section.scrollIntoView());
    },
  },
  { name: 'doctor', path: '/doctor' },
  {
    name: 'doctor-again',
    path: '/doctor',
    situation: { library: 'empty' },
    prepare: async (page) => {
      await page.locator('main button:has(svg.lucide-refresh-cw)').click();
      await page.locator('main [role=status] span + span.text-small').waitFor();
    },
  },
  {
    name: 'translate-language',
    path: '/queue/r-done',
    prepare: async (page) => {
      await page.locator('main button:has(svg.lucide-languages)').first().click();
      await page.locator('dialog p.text-caption').waitFor();
    },
  },
  { name: 'settings-guest', path: '/settings', situation: { guest: true } },
  { name: 'glossary', path: '/settings/glossary' },
  { name: 'glossary-empty', path: '/settings/glossary', situation: { library: 'empty' } },
  {
    name: 'glossary-term',
    path: '/settings/glossary?artist=Someone%20new',
    prepare: async (page) => {
      await page.locator('main ul').first().getByRole('button').nth(1).click();
      await page.locator('main textarea').first().fill('Another word');
    },
  },
  {
    name: 'glossary-delete',
    path: '/settings/glossary',
    prepare: async (page) => {
      const terms = page.locator('main ul').first();
      await terms.getByRole('button').last().click();
      await terms.locator('textarea').last().waitFor();
      await terms.getByRole('button').nth(2).click();
      await page.getByRole('dialog').waitFor();
    },
  },
  { name: 'not-found', path: '/nowhere' },
  {
    name: 'components',
    path: '/dev/components',
    // it shows skeletons for good, so only its title says that it is there
    prepare: (page) => page.getByRole('heading', { name: 'Components', exact: true }).waitFor(),
  },
];
