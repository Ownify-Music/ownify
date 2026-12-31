import {
  backButton,
  init,
  initData,
  isTMA,
  miniApp,
  swipeBehavior,
  themeParams,
  viewport,
} from '@tma.js/sdk';
import type { TmaUser } from '../api/types';

const INIT_DATA_STORAGE_KEY = 'ownify_tma_init_data';

/** Does what this client of Telegram can do; an older one is left alone. */
function attempt(action: () => void): boolean {
  try {
    action();
    return true;
  } catch {
    return false;
  }
}

/**
 * Telegram closes a Mini App at a swipe down anywhere on the page: a finger
 * that meant to scroll or to put a sheet away closed everything. Without it
 * the header of Telegram still closes the app. Clients older than Mini Apps
 * 7.7 cannot switch it off.
 */
export function keepOpenOnSwipes(): void {
  if (!swipeBehavior.isSupported()) return;
  attempt(() => {
    swipeBehavior.mount();
    swipeBehavior.disableVertical();
  });
}

/**
 * Whether a swipe down closes the whole app whatever a page does: then no
 * sheet offers to be closed by one.
 */
export function swipesCloseTheApp(): boolean {
  return isTMA() && !swipeBehavior.isSupported();
}

/** Starts the SDK. Outside Telegram nothing of it works, and nothing fails. */
export function startTelegram(): void {
  if (!attempt(() => init())) return;
  // without it the SDK knows neither the user nor their language
  attempt(() => initData.restore());
  // it mounts the theme params too; they alone are what remains without it
  if (!attempt(() => miniApp.mount())) attempt(() => themeParams.mount());
  if (backButton.isSupported()) attempt(() => backButton.mount());
  keepOpenOnSwipes();
  // The safe areas come as CSS variables. Some desktops never answer.
  viewport
    .mount()
    .then(() => viewport.bindCssVars())
    .catch(() => undefined);
}

/** The user Telegram names, known before the server answers. */
export function telegramUser(): TmaUser | null {
  const user = initData.user();
  if (!user) return null;
  return {
    id: user.id,
    first_name: user.first_name,
    last_name: user.last_name ?? null,
    username: user.username ?? null,
    photo_url: user.photo_url ?? null,
    is_premium: user.is_premium ?? false,
  };
}

/** The language of the Telegram client (an IETF tag). */
export function telegramLanguage(): string | null {
  return initData.user()?.language_code ?? null;
}

function launchData(part: string): string | null {
  return new URLSearchParams(part.replace(/^[#?]/, '')).get('tgWebAppData');
}

/**
 * What proves to the server who opened the app; empty outside Telegram. The
 * SDK refuses what it does not understand, the server may still accept it.
 */
export function telegramInitData(): string {
  const raw =
    initData.raw() ||
    launchData(window.location.hash) ||
    launchData(window.location.search);
  try {
    if (raw) sessionStorage.setItem(INIT_DATA_STORAGE_KEY, raw);
    return raw || (sessionStorage.getItem(INIT_DATA_STORAGE_KEY) ?? '');
  } catch {
    // no storage: a reload has only the launch params
    return raw ?? '';
  }
}
