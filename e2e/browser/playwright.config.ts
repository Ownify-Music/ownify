import { defineConfig } from '@playwright/test';

/**
 * The Mini App of the running stack, opened through the gateway as Telegram
 * opens it: `python -m e2e` starts this and passes the signed launch data.
 */
export default defineConfig({
  // specs/ is the core's, module/ that of the edition's module
  testDir: '.',
  timeout: 30_000,
  expect: { timeout: 10_000 },
  workers: 1,
  reporter: [['list']],
  outputDir: '/tmp/results',
  use: {
    baseURL: 'http://gateway',
    browserName: process.env.ON === 'firefox' ? 'firefox' : 'chromium',
    viewport: { width: 390, height: 800 },
    actionTimeout: 8_000,
  },
});
