import {
  backButton,
  initData,
  init as initSdk,
  isTMA,
  miniApp,
  mockTelegramEnv,
  themeParams,
  viewport,
} from '@telegram-apps/sdk-react';
import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { setAuthErrorHandler, setInitDataRaw } from '../api/client';
import type { TmaUser } from '../api/types';
import { keepOpenOnSwipes } from './swipes';
import { startTheme } from './theme';

const MOCK_INIT_DATA_HASH =
  '89d6079ad6762351f38c6dbbc41bb53048019256a9443988af7a48bcad16ba31';

const INIT_DATA_STORAGE_KEY = 'ownify_tma_init_data';

// The mock Telegram environment (a fixed dev user + TMA_DEV_MODE hash) exists
// only in `vite dev`: in a production build this constant is `false`, the
// mock branches are removed, and a page opened outside Telegram sends no
// initData — the backend answers 401 and the app shows "Reopen the app from
// Telegram".
const MOCK_ENABLED = import.meta.env.DEV;

const MOCK_USER: TmaUser = {
  id: 0,
  first_name: 'Dev',
  last_name: 'User',
  username: 'ownifydev',
  photo_url: null,
  is_premium: false,
};

/** Why the whole app is closed: opened outside Telegram, or not for this user. */
export type AuthProblem = 'unauthorized' | 'forbidden';

export interface TelegramContextValue {
  user: TmaUser | null;
  /** The language Telegram reports for the user (an IETF tag). */
  languageCode: string | null;
  /** Telegram draws a back button around the app. */
  ownBackButton: boolean;
  authError: AuthProblem | null;
}

let bootstrapDone = false;
let bootstrappedMocked = false;

function buildMockInitData(): string {
  const params = new URLSearchParams({
    user: JSON.stringify({
      id: MOCK_USER.id,
      first_name: MOCK_USER.first_name,
      last_name: MOCK_USER.last_name,
      username: MOCK_USER.username,
      language_code: 'en',
    }),
    auth_date: String(Math.floor(Date.now() / 1000)),
    // required by the SDK's init-data parser (Bot API 8.0); the backend's
    // dev mode checks only the mock hash and the user
    signature: 'mock-signature',
    hash: MOCK_INIT_DATA_HASH,
  });
  return params.toString();
}

function bootstrap(): void {
  if (bootstrapDone) {
    return;
  }
  bootstrapDone = true;

  bootstrappedMocked = MOCK_ENABLED && !isTMA();
  if (MOCK_ENABLED && bootstrappedMocked) {
    const mockData = buildMockInitData();
    sessionStorage.setItem('tgWebAppInitData', mockData);
    mockTelegramEnv({
      launchParams: new URLSearchParams({
        tgWebAppData: mockData,
        tgWebAppPlatform: 'web',
        tgWebAppVersion: '8.0',
        // required by the SDK's launch-params parser
        tgWebAppThemeParams: '{}',
      }),
    });
  }

  try {
    initSdk();
  } catch {
    // outside Telegram (production build): no launch params — the backend's
    // 401 drives the "Reopen the app from Telegram" screen
  }

  // Without it the SDK knows neither the user nor their language.
  try {
    initData.restore();
  } catch {
    // no launch params
  }

  // Synchronous mounts: the async `miniApp.mount()` mounts the theme params
  // itself, so a second `themeParams.mount()` racing it failed with an
  // unhandled ConcurrentCallError. `miniApp.mountSync()` mounts both; the
  // theme params alone are the fallback without mini app support.
  try {
    miniApp.mountSync();
  } catch {
    try {
      themeParams.mountSync();
    } catch {
      // platform without theme params support
    }
  }
  if (backButton.isSupported()) {
    try {
      backButton.mount();
    } catch {
      // mount may reject on some platforms
    }
  }
  keepOpenOnSwipes();
  startTheme();
  // The safe areas come as CSS variables. The viewport is unavailable on some
  // desktops (mount() rejects) and outside Mini Apps (it throws).
  try {
    viewport
      .mount()
      .then(() => viewport.bindCssVars())
      .catch(() => undefined);
  } catch {
    // no safe areas
  }
}

function readUser(): TmaUser | null {
  try {
    const u = initData.user();
    if (!u) {
      return null;
    }
    return {
      id: u.id,
      first_name: u.first_name,
      last_name: u.last_name ?? null,
      username: u.username ?? null,
      photo_url: u.photo_url ?? null,
      is_premium: u.is_premium ?? false,
    };
  } catch {
    return null;
  }
}

function readLanguageCode(): string | null {
  try {
    return initData.user()?.language_code ?? null;
  } catch {
    return null;
  }
}

function readStoredInitData(): string {
  try {
    return sessionStorage.getItem(INIT_DATA_STORAGE_KEY) ?? '';
  } catch {
    return '';
  }
}

function storeInitData(raw: string): void {
  if (!raw) {
    return;
  }
  try {
    sessionStorage.setItem(INIT_DATA_STORAGE_KEY, raw);
  } catch {
    // storage unavailable — the next reload falls back to the launch params
  }
}

function extractTelegramRawInitData(): string {
  try {
    const raw = initData.raw();
    if (raw) return raw;
  } catch {
    // ignore
  }

  if (typeof window !== 'undefined') {
    const tg = (window as any).Telegram?.WebApp;
    if (tg?.initData) {
      return tg.initData;
    }
  }

  if (typeof window !== 'undefined' && window.location.hash) {
    const hash = window.location.hash.startsWith('#')
      ? window.location.hash.substring(1)
      : window.location.hash;
    const hashParams = new URLSearchParams(hash);
    const tgWebAppData = hashParams.get('tgWebAppData');
    if (tgWebAppData) {
      return tgWebAppData;
    }
  }

  if (typeof window !== 'undefined' && window.location.search) {
    const searchParams = new URLSearchParams(window.location.search);
    const tgWebAppData = searchParams.get('tgWebAppData');
    if (tgWebAppData) {
      return tgWebAppData;
    }
  }

  if (MOCK_ENABLED && bootstrappedMocked) {
    return buildMockInitData();
  }

  return readStoredInitData();
}

const TelegramContext = createContext<TelegramContextValue | null>(null);

export function TelegramProvider({ children }: { children: ReactNode }) {
  bootstrap();
  const [user, setUser] = useState<TmaUser | null>(readUser);
  const [languageCode] = useState(readLanguageCode);
  const [authError, setAuthError] = useState<AuthProblem | null>(null);

  // while rendering: the first queries of the pages need it already
  useState(() => {
    const raw = extractTelegramRawInitData();
    storeInitData(raw);
    setInitDataRaw(raw);
  });

  useEffect(() => {
    setAuthErrorHandler((status) => {
      if (status === 401) {
        setUser(null);
        setAuthError('unauthorized');
      } else {
        setAuthError('forbidden');
      }
    });
    return () => {
      setAuthErrorHandler(null);
    };
  }, []);

  const value = useMemo<TelegramContextValue>(
    () => ({
      user,
      languageCode,
      ownBackButton: !bootstrappedMocked && backButton.isSupported(),
      authError,
    }),
    [user, languageCode, authError],
  );

  return (
    <TelegramContext.Provider value={value}>
      {children}
    </TelegramContext.Provider>
  );
}

export function useTelegramContext(): TelegramContextValue {
  const ctx = useContext(TelegramContext);
  if (!ctx) {
    throw new Error('useTelegramContext must be used within TelegramProvider');
  }
  return ctx;
}
