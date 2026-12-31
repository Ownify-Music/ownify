import type {
  CheckView,
  ChecksView,
  Device,
  GlossaryHint,
  GlossaryTerm,
  Invitation,
  Person,
  ServerSettingsValues,
  UsageView,
} from '../../src/api/types';
import { ago } from './samples';

export const glossaryTerms: GlossaryTerm[] = [
  { id: 1, original: '風', translation: 'the wind', note: null },
  { id: 2, original: 'نجمة', translation: 'star', note: 'a person, not the sun' },
  {
    id: 3,
    original: 'Donaudampfschifffahrtsgesellschaftskapitän of the northern lights',
    translation: 'the captain of a company that ran steamships on the river long ago',
    note: 'informal address',
  },
];

export const glossaryHints: GlossaryHint[] = [
  {
    original: 'Everything in its right place',
    translations: ['All where it belongs', 'Everything as it should be', 'In order'],
    songs: 4,
  },
  { original: '光', translations: ['light', 'a ray'], songs: 2 },
];

export const serverSettings: ServerSettingsValues = {
  lyrics_translation_enabled: true,
  lyrics_target_language: '',
  lyrics_mode: 'translated',
  lyrics_cjk_romanize: false,
  interface_default_language: 'en',
  user_max_requests_per_day: 20,
  user_max_active_requests: 0,
  user_max_llm_tokens_per_day: 50_000,
  llm_daily_budget_usd: 2,
};

const use = (calls: number, tokens: number, cost_usd: number | null) => ({
  calls,
  tokens,
  cost_usd,
});

export const usage: UsageView = {
  own: {
    today: use(3, 4_200, 0.0041),
    week: use(41, 61_300, 0.09),
    month: use(388, 1_204_500, 1.73),
  },
  server: {
    today: use(512, 1_450_000, 2.04),
    week: use(2_911, 8_200_410, 11.8),
    month: use(12_240, 31_900_210, 46.15),
    budget_usd: 2,
    spent_today_usd: 2.04,
    paused: true,
    people: [
      { telegram_user_id: 2, name: 'محمد', use: use(9_000, 30_695_710, 44.42) },
      { telegram_user_id: 1, name: 'Alexandrina', use: use(388, 1_204_500, 1.73) },
    ],
    extensions: [{ name: 'discovery', use: use(31, 120_000, null) }],
    models: [
      { name: 'a-provider/a-model-with-a-long-name-instruct', use: use(12_240, 1, 46.15) },
    ],
  },
};

export function checks(good: boolean): ChecksView {
  const row = (
    name: string,
    state: CheckView['state'],
    more: Partial<CheckView> = {},
  ): CheckView => ({
    name,
    state,
    label: null,
    extension: null,
    code: null,
    params: {},
    ...more,
  });
  const wrong = good
    ? []
    : [
        row('navidrome', 'failed', {
          label: 'Navidrome',
          code: 'navidrome_login_rejected',
        }),
        row('translation', 'warning', { code: 'budget_without_prices' }),
        row('backups', 'failed', { code: 'backup_unreadable' }),
      ];
  return {
    problems: wrong.length,
    items: [
      row('bot', 'ok'),
      row('database', 'ok'),
      ...wrong,
      row('lyrics', 'ok'),
      row('disk', 'ok'),
      row('offsite', 'off'),
    ],
  };
}

export const people: Person[] = [
  {
    id: 0,
    name: 'Alexandrina',
    username: 'alexandrina_with_a_long_name_1',
    is_admin: true,
    removable: false,
    joined_at: null,
    limits: { requests_per_day: 0, active_requests: 0, llm_tokens_per_day: 0 },
    own_limits: { requests_per_day: null, active_requests: null, llm_tokens_per_day: null },
    use: { requests: 2, active: 1, llm_tokens: 12345 },
  },
  {
    id: 1_987_654_321,
    name: null,
    username: null,
    is_admin: false,
    removable: false,
    joined_at: null,
    limits: { requests_per_day: 20, active_requests: 0, llm_tokens_per_day: 50_000 },
    own_limits: { requests_per_day: null, active_requests: null, llm_tokens_per_day: null },
    use: { requests: 3, active: 1, llm_tokens: 24690 },
  },
  {
    id: 2,
    name: 'Донаудампфшиффартсгезельшафт Константинопольская',
    username: 'masha',
    is_admin: false,
    removable: true,
    joined_at: ago(700),
    limits: { requests_per_day: 5, active_requests: 2, llm_tokens_per_day: 1_000_000 },
    own_limits: { requests_per_day: 5, active_requests: 2, llm_tokens_per_day: 1_000_000 },
    use: { requests: 4, active: 1, llm_tokens: 37035 },
  },
  {
    id: 3,
    name: 'أم كلثوم',
    username: null,
    is_admin: false,
    removable: true,
    joined_at: ago(30),
    limits: { requests_per_day: 20, active_requests: 0, llm_tokens_per_day: 50_000 },
    own_limits: { requests_per_day: null, active_requests: null, llm_tokens_per_day: null },
    use: { requests: 5, active: 1, llm_tokens: 49380 },
  },
];

export const invitations: Invitation[] = [
  { id: 2, created_at: ago(20), expires_at: ago(-148), created_by: 'Alexandrina' },
  { id: 1, created_at: ago(90), expires_at: ago(-78), created_by: null },
];

export const devices: Device[] = [
  { name: 'Firefox on Linux', kind: 'browser' as const, last_address: '192.0.2.17' },
  {
    name: 'Terminal of the computer in the living room',
    kind: 'program' as const,
    last_address: '2001:db8:85a3:8d3:1319:8a2e:370:7348',
  },
  { name: 'Phone', kind: 'android' as const, last_address: null },
].map((device, index) => ({
  ...device,
  id: `d-${index}`,
  created_at: ago(24 * 40),
  last_seen_at: ago(1 + 24 * 9 * index),
  current: index === 0,
}));
