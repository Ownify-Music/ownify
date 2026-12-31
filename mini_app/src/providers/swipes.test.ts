import { mockTelegramEnv, init } from '@telegram-apps/sdk-react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { keepOpenOnSwipes } from './swipes';

const sent: [string, unknown][] = [];

/** The real SDK in a client of this version. */
function client(version: string) {
  mockTelegramEnv({
    launchParams: new URLSearchParams({
      tgWebAppPlatform: 'android',
      tgWebAppVersion: version,
      tgWebAppThemeParams: '{}',
    }),
    onEvent: ([name, payload]) => {
      sent.push([name, payload]);
    },
  });
  init();
}

beforeEach(() => {
  sent.length = 0;
  const stored = new Map<string, string>();
  const page = {
    location: { href: 'https://music.example/', hash: '', search: '' },
    performance: { getEntriesByType: () => [] },
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
    parent: { postMessage: () => undefined },
  };
  vi.stubGlobal('window', page);
  // the SDK adds a style of its own
  vi.stubGlobal('document', {
    createElement: () => ({}),
    head: { appendChild: () => undefined },
  });
  vi.stubGlobal('sessionStorage', {
    getItem: (key: string) => stored.get(key) ?? null,
    setItem: (key: string, value: string) => stored.set(key, value),
  });
});

const swipes = () => sent.filter(([name]) => name === 'web_app_setup_swipe_behavior');

describe('keepOpenOnSwipes', () => {
  it('leaves an old client alone', () => {
    client('7.6');
    keepOpenOnSwipes();
    expect(swipes()).toEqual([]);
  });

  it('tells Telegram not to close the app at a swipe down', () => {
    client('7.7');
    keepOpenOnSwipes();
    expect(swipes()).toEqual([
      ['web_app_setup_swipe_behavior', { allow_vertical_swipe: false }],
    ]);
  });
});
