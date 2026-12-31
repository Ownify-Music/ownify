import { defineConfig } from '@playwright/test';

const PORT = 5199;
/** Git, Docker and Tailwind skip this folder already. */
const APP = 'node_modules/.e2e-app';

/**
 * The screenshot pass (`npm run e2e`): every screen in several languages, both
 * themes and three widths, with the answers of `e2e/answers/` instead of a
 * server. The app is a development build, because only there the Telegram
 * environment is a mock and React warns about mistakes. It is built once and
 * served as files: the dev server would send hundreds of modules for each
 * screen, which takes more than three times as long.
 */
export default defineConfig({
  testDir: 'e2e',
  outputDir: 'e2e-results/failures',
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  workers: process.env.E2E_WORKERS ? Number(process.env.E2E_WORKERS) : undefined,
  timeout: 90_000,
  reporter: [['list']],
  use: { baseURL: `http://localhost:${PORT}`, actionTimeout: 15_000 },
  webServer: {
    command: [
      'node scripts/collect-extensions.mjs',
      `npx vite build --mode development --minify false --outDir ${APP}`,
      `npx vite preview --outDir ${APP} --port ${PORT} --strictPort`,
    ].join(' && '),
    // `vite build` is a production build unless this says otherwise
    env: { NODE_ENV: 'development' },
    url: `http://localhost:${PORT}`,
    timeout: 120_000,
  },
});
