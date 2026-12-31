import { mockTelegramEnv } from '@tma.js/sdk';

const MOCK_INIT_DATA_HASH =
  '89d6079ad6762351f38c6dbbc41bb53048019256a9443988af7a48bcad16ba31';

const USER = {
  id: 0,
  first_name: 'Dev',
  last_name: 'User',
  username: 'ownifydev',
  language_code: 'en',
};

function mockInitData(): string {
  return new URLSearchParams({
    user: JSON.stringify(USER),
    auth_date: String(Math.floor(Date.now() / 1000)),
    // the SDK's parser asks for it; the backend's dev mode checks only the
    // mock hash and the user
    signature: 'mock-signature',
    hash: MOCK_INIT_DATA_HASH,
  }).toString();
}

/**
 * Telegram as a development build sees it in a browser: a fixed user whom the
 * backend accepts only with `TMA_DEV_MODE`.
 */
export function mockTelegram(): void {
  mockTelegramEnv({
    launchParams: new URLSearchParams({
      tgWebAppData: mockInitData(),
      tgWebAppPlatform: 'web',
      tgWebAppVersion: '8.0',
      // the SDK's parser asks for it
      tgWebAppThemeParams: '{}',
    }),
  });
}
