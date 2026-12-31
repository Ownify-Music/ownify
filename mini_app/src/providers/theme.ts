import { miniApp } from '@telegram-apps/sdk-react';
import type { Theme } from '../api/types';

export type AppliedTheme = 'light' | 'dark';

const STORAGE_KEY = 'ownify_theme';
const DARK_DEVICE = '(prefers-color-scheme: dark)';

let chosen: Theme = 'system';

/** The palette a setting means on this device. */
export function resolveTheme(theme: Theme, deviceIsDark: boolean): AppliedTheme {
  if (theme === 'system') return deviceIsDark ? 'dark' : 'light';
  return theme;
}

/**
 * Paint the first screen: in the theme of the last visit, so a chosen one
 * does not flash while the settings load, else as on the device. From then
 * on `system` follows the device. Call once, after the Telegram SDK started.
 */
export function startTheme(): void {
  chosen = rememberedTheme();
  paint();
  window.matchMedia(DARK_DEVICE).addEventListener('change', paint);
}

/** Apply the user's setting and keep it for the next start. */
export function applyTheme(theme: Theme): void {
  chosen = theme;
  try {
    localStorage.setItem(STORAGE_KEY, theme);
  } catch {
    // storage unavailable: the next start begins with the device's theme
  }
  paint();
}

function rememberedTheme(): Theme {
  try {
    const theme = localStorage.getItem(STORAGE_KEY);
    return theme === 'light' || theme === 'dark' ? theme : 'system';
  } catch {
    return 'system';
  }
}

function paint(): void {
  const root = document.documentElement;
  root.dataset.theme = resolveTheme(chosen, window.matchMedia(DARK_DEVICE).matches);
  const tokens = getComputedStyle(root);
  paintTelegramChrome(
    tokens.getPropertyValue('--surface').trim(),
    tokens.getPropertyValue('--bg').trim(),
  );
}

/** The header and the background Telegram draws around the app. */
function paintTelegramChrome(header: string, background: string): void {
  try {
    if (header && miniApp.setHeaderColor.isAvailable()) {
      miniApp.setHeaderColor(header as `#${string}`);
    }
    if (background && miniApp.setBackgroundColor.isAvailable()) {
      miniApp.setBackgroundColor(background as `#${string}`);
    }
  } catch {
    // outside Telegram or an old client: the page itself is still painted
  }
}
