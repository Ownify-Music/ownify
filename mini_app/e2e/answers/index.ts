/**
 * What the server answers in the screenshot pass. Titles are long, short,
 * without a cover and in several scripts on purpose. A module adds and replaces
 * answers with its own (`extensions/<name>/tests/mini_app/screens.ts`).
 */
import type {
  DeviceCode,
  EffectiveSettings,
  Invitation,
  NewInvitation,
  StorageView,
  TmaMe,
} from '../../src/api/types';
import { containers, remoteJob } from './containers';
import {
  album,
  albums,
  artistProfile,
  artists,
  deletionPreview,
  found,
  genres,
  inbox,
} from './library';
import { everyones, failed, gone, history, requestDetail, working } from './requests';
import { ago } from './samples';
import {
  checks,
  glossaryHints,
  glossaryTerms,
  invitations,
  people,
  serverSettings,
  usage,
  devices,
} from './settings';
import type { Answers, Situation } from './situation';
import {
  silentTracks,
  similarTracks,
  sungLines,
  trackFacts,
  trackLyrics,
  waveform,
} from './track';

export { coreData, type CoreData } from './requests';
export type { Answers, Situation } from './situation';

const NAVIDROME_DOWN = 502;

export function coreAnswers(situation: Situation): Answers {
  const { locale, theme, library, modules } = situation;
  const values: EffectiveSettings['values'] = {
    translation: situation.translationOff ? 'off' : 'auto',
    target_language: 'pt',
    lyrics_mode: 'bilingual',
    cjk_romanize: true,
    weekly_album: !situation.translationOff,
    notify_lyrics: true,
    notify_scans: false,
    quiet_hours: '23-08',
    theme,
    interface_language: locale,
  };
  const settings: EffectiveSettings = {
    values,
    defaults: values,
    customized: ['target_language', 'theme'],
    locked: situation.translationOff
      ? { translation: 'translation_disabled', weekly_album: 'weekly_album_disabled' }
      : {},
    recent_languages: ['de'],
  };
  const counts = { artists: 128, albums: 1480, tracks: 19_872 };
  const me: TmaMe = {
    user: {
      id: 0,
      first_name: 'Alexandrina',
      last_name: null,
      username: null,
      photo_url: null,
      is_premium: false,
    },
    library: library
      ? { empty: { artists: 0, albums: 0, tracks: 0 }, down: null }[library]
      : counts,
    locale,
    dev_mode: false,
    version: '0.2.0',
    disk_low: situation.diskLow === true,
    is_admin: !situation.guest,
    bot_username: 'ownify_bot',
    several_people: true,
  };
  const down = library === 'down' ? NAVIDROME_DOWN : undefined;
  const none = library === 'empty';
  return {
    '/me': me,
    '/extensions': { enabled: modules },
    '/settings': settings,
    '/remote-extensions': { items: containers(situation.containers) },
    '/remote-extensions/demo/actions/action0': remoteJob,
    '/extension-jobs/job-1': remoteJob,
    '/queue': { items: none ? [] : [working] },
    '/queue/everyone': { items: everyones, total: everyones.length },
    '/history': { items: none ? [] : history, total: none ? 0 : history.length },
    '/albums': down ?? { items: none ? [] : albums.slice(0, 29), offset: 0, size: 30 },
    '/people': { items: people },
    '/devices': { items: devices },
    '/devices/codes': {
      code: 'K7MW-Q4RD',
      expires_at: new Date(Date.now() + 581_000).toISOString(),
    } satisfies DeviceCode,
    '/server-settings': { values: serverSettings, defaults: serverSettings, customized: [] },
    '/usage': situation.guest ? { ...usage, server: null } : usage,
    '/checks': checks(situation.library === 'empty'),
    '/translation-estimate': { calls: 1.4, tokens: 2310.5, cost_usd: 0.0031 },
    // a new one, and the list of the open ones
    '/invitations': {
      id: 3,
      token: 'Zk3mV0t9Qw1xRb7uYc5nHs2dLf8gJp4a',
      expires_at: ago(-168),
      items: invitations,
    } satisfies NewInvitation & { items: Invitation[] },
    '/storage': {
      total_bytes: 2_000_398_934_016,
      free_bytes: situation.diskLow ? 5_368_709_120 : 734_003_200_000,
      low: situation.diskLow === true,
      warn_below_bytes: 10_737_418_240,
      scan_interval_hours: 24,
      areas: [
        { name: 'library', bytes: 912_680_550_400, cleanable_bytes: 38_000_000 },
        { name: 'import', bytes: 41_200_300_000, cleanable_bytes: 0 },
        { name: 'backups', bytes: 1_288_490_188, cleanable_bytes: 0 },
      ],
      can_clean_up: true,
    } satisfies StorageView,
    '/library/import': inbox(situation),
    '/silence': situation.library === 'empty' ? { items: [] } : silentTracks,
    '/tracks/s-1/waveform': waveform,
    '/weekly-album': { album: none || down ? null : albums[2] },
    '/glossary': {
      artists:
        situation.library === 'empty'
          ? []
          : [{ key: 'a', name: artists[2].name, terms: glossaryTerms.length }],
    },
    '/glossary/terms': glossaryTerms,
    '/glossary/hints': glossaryHints,
    '/genres': down ?? { items: none ? [] : genres },
    '/stats': {
      ...(situation.library === 'down'
        ? { artists: null, albums: null, tracks: null, genres: null }
        : { artists: 312, albums: 1480, tracks: 18_204, genres }),
      size_bytes: 512_000_000_000,
      lyrics: { translated: 11_602, synced: 9210, plain: 4000, instrumental: 512 },
    },
    '/albums/al-2': down ?? album,
    '/tracks/s-1': trackFacts(situation.track),
    '/tracks/s-1/words': { lines: sungLines },
    '/tracks/s-1/lyrics': trackLyrics(situation),
    '/tracks/s-1/similar': similarTracks(situation.similar),
    '/artists': down ?? { items: none ? [] : artists, total: artists.length },
    '/artists/ar-1': down ?? { ...artists[2], albums: albums.slice(0, 5) },
    '/artists/ar-1/about': down ?? artistProfile(situation.artist),
    '/search-library': down ?? found,
    '/requests/r-lyrics': requestDetail(working),
    '/requests/r-done': requestDetail(history[0]),
    '/requests/r-failed': requestDetail(failed),
    '/requests/r-gone': requestDetail(gone, {
      audio_quality: null,
      album_id: null,
      cover_art_id: null,
      untranslated_tracks: 0,
      tracks: [],
    }),
    '/library/delete/preview': situation.deletion ? 403 : deletionPreview,
  };
}
