import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: {
    rollupOptions: {
      output: {
        // one chunk per language: src/locales/<core or module>/<locale>/*.ftl
        manualChunks: (id) => {
          const locale = /\/src\/locales\/[^/]+\/([^/]+)\/[^/]+\.ftl/.exec(id)?.[1];
          return locale && locale !== 'en' ? `texts-${locale}` : undefined;
        },
      },
    },
  },
  // tests get stylesheets empty; the contrast test reads the real one
  // e2e/ belongs to Playwright
  test: { include: ['src/**/*.test.ts'], css: { include: [/src\/styles\.css/] } },
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
});
