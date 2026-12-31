/** Radar's screens and answers for the Mini App's screenshot pass. */
import type { Answers, CoreData, Situation } from '../../../../mini_app/e2e/answers';
import type { Screen } from '../../../../mini_app/e2e/screens';

const PAGE = 'main section [aria-pressed]';

export const screens: Screen[] = [
  { name: 'radar', path: '/radar' },
  {
    name: 'radar-album',
    path: '/radar?album=al-2',
    prepare: (page) => page.locator('main .lucide-plus').waitFor({ state: 'detached' }),
  },
  {
    name: 'radar-tracks',
    path: '/radar',
    prepare: async (page) => {
      await page.locator(PAGE).nth(2).click();
      await page.locator('main button:has(svg.lucide-plus)').click();
      await page.getByRole('dialog').locator('input').fill('radio');
      await page.getByRole('dialog').locator('li button').first().waitFor();
    },
  },
  { name: 'radar-running', path: '/radar?job=running', loading: true },
  { name: 'radar-empty', path: '/radar?job=none' },
  { name: 'radar-no-key', path: '/radar?job=no-key' },
];

const cover = null;
const picks = [
  ['Radiohead', 'Airbag', 'OK Computer', 'The same uneasy guitars over a drum loop, one record later.'],
  [
    'An Orchestra With an Equally Long Name feat. Somebody Else',
    'This Must Be the Place (Naive Melody) and a Few More Words',
    'Speaking in Tongues (Deluxe Edition)',
    'It keeps the groove small and lets one warm line repeat until it means something, much as your tracks do in the evening hours.',
  ],
  ['Кино', 'Звезда по имени Солнце', 'Звезда по имени Солнце', 'Сухие барабаны и спокойный голос.'],
  ['はっぴいえんど', '風をあつめて', '風街ろまん', '静かなギターと歩くようなテンポ。'],
  ['فيروز', 'أنت عمري', null, 'صوت قريب وهادئ.'],
].map(([artist, title, album, reason], index) => ({
  artist,
  title,
  album,
  year: index === 4 ? null : 1997 + index,
  cover,
  reason,
  source: index % 2 ? 'itunes' : 'deezer',
  source_id: String(100 + index),
  link: `https://www.deezer.com/track/${100 + index}`,
}));

const job = (id: string, more: object) => ({
  id,
  extension: 'discovery',
  action: 'similar',
  state: 'done',
  progress: null,
  note: null,
  message: null,
  data: null,
  open_path: null,
  error_code: null,
  created_at: new Date(Date.now() - 3 * 3_600_000).toISOString(),
  ...more,
});

const manifest = {
  name: 'discovery',
  title: 'Radar',
  settings: [],
  actions: [
    { id: 'pick', label: 'New selection', targets: [], icon: 'radar' },
    { id: 'preview', label: 'Preview', targets: [], icon: 'headphones' },
  ],
};

export function answers(_situation: Situation, core: Answers, _make: CoreData): Answers {
  const known = core['/remote-extensions'] as { items: object[] };
  return {
    '/remote-extensions': { items: [...known.items, manifest] },
    '/remote-extensions/discovery/jobs': {
      items: [job('last', { action: 'pick', data: { about: '', picks } })],
    },
    '/extension-jobs/running': job('running', {
      state: 'running',
      progress: 35,
      note: 'Checking the tracks…',
    }),
    '/extension-jobs/none': null,
    '/extension-jobs/no-key': job('no-key', {
      state: 'failed',
      message: 'Radar needs a language model, and this server has no key for one.',
      error_code: 'extension_failed',
    }),
    '/library/lookup': { found: ['al-1', null, null, null, null] },
  };
}
