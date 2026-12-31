import { beforeEach, describe, expect, it, vi } from 'vitest';

const setHeaderColor = Object.assign(vi.fn(), { isAvailable: () => true });
const setBackgroundColor = Object.assign(vi.fn(), { isAvailable: () => true });
vi.mock('@telegram-apps/sdk-react', () => ({
  miniApp: { setHeaderColor, setBackgroundColor },
}));

const COLOURS: Record<string, Record<string, string>> = {
  light: { '--surface': ' #ffffff', '--bg': ' #f5f5f3' },
  dark: { '--surface': ' #18191c', '--bg': ' #111214' },
};

let dataset: Record<string, string>;
let stored: Map<string, string>;
let device: { matches: boolean; onChange: () => void };

/** The page on a light or a dark device, as a fresh start sees it. */
async function start(theme?: string) {
  vi.resetModules();
  if (theme) stored.set('ownify_theme', theme);
  const module = await import('./theme');
  module.startTheme();
  return module;
}

function switchDevice(dark: boolean) {
  device.matches = dark;
  device.onChange();
}

beforeEach(() => {
  dataset = {};
  stored = new Map();
  device = { matches: false, onChange: () => undefined };
  vi.clearAllMocks();
  vi.stubGlobal('document', { documentElement: { dataset } });
  vi.stubGlobal('window', {
    matchMedia: () => ({
      get matches() {
        return device.matches;
      },
      addEventListener: (_: string, listener: () => void) => {
        device.onChange = listener;
      },
    }),
  });
  vi.stubGlobal('getComputedStyle', () => ({
    getPropertyValue: (name: string) => COLOURS[dataset.theme][name],
  }));
  vi.stubGlobal('localStorage', {
    getItem: (key: string) => stored.get(key) ?? null,
    setItem: (key: string, value: string) => stored.set(key, value),
  });
});

describe('the theme', () => {
  it('follows the device, also while the app is open', async () => {
    const { applyTheme } = await start();
    expect(dataset.theme).toBe('light');

    switchDevice(true);
    expect(dataset.theme).toBe('dark');

    applyTheme('system');
    expect(dataset.theme).toBe('dark');
  });

  it('stays as chosen when the device changes', async () => {
    const { applyTheme } = await start();
    applyTheme('light');

    switchDevice(true);

    expect(dataset.theme).toBe('light');
  });

  it('starts as it was chosen the last time', async () => {
    const { applyTheme } = await start();
    applyTheme('dark');

    await start();

    expect(dataset.theme).toBe('dark');
  });

  it('starts as on the device when the stored value is unknown', async () => {
    await start('telegram');

    expect(dataset.theme).toBe('light');
  });

  it("paints Telegram's header and background with every change", async () => {
    const { applyTheme } = await start();
    applyTheme('dark');

    expect(setHeaderColor.mock.calls).toEqual([['#ffffff'], ['#18191c']]);
    expect(setBackgroundColor.mock.calls).toEqual([['#f5f5f3'], ['#111214']]);
  });
});
