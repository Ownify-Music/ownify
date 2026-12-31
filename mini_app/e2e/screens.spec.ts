import { existsSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { expect, test, type Browser, type Page } from '@playwright/test';
import languages from '../../locales/languages.json' with { type: 'json' };
import { coreAnswers, coreData, type Situation } from './answers';
import { findLayoutProblems } from './layout';
import { serve } from './server';
import { CORE_SCREENS, type ModuleScreens, type Screen } from './screens';

const list = (value: string | undefined, all: string[]) =>
  value === 'all' ? all : value?.split(',');

const ALL_LOCALES = languages.map((language) => language.locale);
const LOCALES =
  list(process.env.E2E_LOCALES, ALL_LOCALES) ??
  ['en', 'de', 'ru', 'ar'].filter((locale) => ALL_LOCALES.includes(locale));
const THEMES = (process.env.E2E_THEMES?.split(',') ?? ['light', 'dark']) as (
  | 'light'
  | 'dark'
)[];
const WIDTHS = process.env.E2E_WIDTHS?.split(',').map(Number) ?? [375, 820, 1280];
const ONLY = process.env.E2E_SCREENS?.split(',');
/** `browser`: every screen as it is outside Telegram. */
const SURROUNDINGS = process.env.E2E_SURROUNDINGS || 'telegram';
const PICTURES = process.env.E2E_PICTURES ?? 'e2e-results/pictures';
const HEIGHTS: Record<number, number> = { 375: 812, 820: 1180, 1280: 860 };

/** The modules of this build that bring screens. */
async function readModules(): Promise<Map<string, ModuleScreens>> {
  const folder = resolve(process.env.OWNIFY_EXTENSIONS_DIR ?? '../extensions');
  const found = new Map<string, ModuleScreens>();
  for (const name of existsSync(folder) ? readdirSync(folder).sort() : []) {
    const file = join(folder, name, 'tests', 'mini_app', 'screens.ts');
    if (existsSync(file)) {
      found.set(name, (await import(pathToFileURL(file).href)) as ModuleScreens);
    }
  }
  return found;
}

const modules = await readModules();
const names = [...modules.keys()];
const edition = names.join('+') || 'core';
const screens = [
  ...CORE_SCREENS,
  ...[...modules.values()].flatMap((module) => module.screens),
].filter((screen) => !ONLY || ONLY.includes(screen.name));

async function open(page: Page, screen: Screen, situation: Situation): Promise<void> {
  const answers = coreAnswers(situation);
  for (const module of modules.values()) {
    Object.assign(answers, module.answers(situation, answers, coreData));
  }
  if (situation.signedOut) for (const path in answers) answers[path] = 401;
  await serve(page, answers);
  await page.goto(screen.path);
  await page.locator('main').waitFor();
  if (screen.path !== '/dev/components' && !screen.loading) {
    await expect(page.locator('.skeleton')).toHaveCount(0);
  }
  await screen.prepare?.(page);
  await page.evaluate(() => document.fonts.ready);
}

async function newPage(browser: Browser, width: number, messages: string[]): Promise<Page> {
  const page = await browser.newPage({
    viewport: { width, height: HEIGHTS[width] ?? 900 },
    reducedMotion: 'reduce',
  });
  page.on('pageerror', (error) => messages.push(`error: ${error.message}`));
  page.on('console', (message) => {
    const text = message.text();
    // a refused answer is part of the "down" screens
    const expected = /Failed to load resource|React DevTools|\[vite\]/.test(text);
    if (['warning', 'error'].includes(message.type()) && !expected) {
      messages.push(`console: ${text}`);
    }
  });
  return page;
}

/** How long one screen may take on a busy machine. */
const SCREEN_LIMIT_MS = 5_000;

for (const locale of LOCALES) {
  for (const theme of THEMES) {
    for (const width of WIDTHS) {
      test(`${edition} ${locale} ${theme} ${width}`, async ({ browser }) => {
        // one test walks through every screen, so its limit grows with them
        test.setTimeout(screens.length * SCREEN_LIMIT_MS);
        const messages: string[] = [];
        const pages = new Map<string, Page>();
        const pageIn = async (surroundings: string) => {
          const opened = pages.get(surroundings);
          if (opened) return opened;
          const page = await newPage(browser, width, messages);
          await page.addInitScript(
            (kind) => sessionStorage.setItem('ownify_dev_surroundings', kind),
            surroundings,
          );
          pages.set(surroundings, page);
          return page;
        };

        for (const screen of screens) {
          const page = await pageIn(screen.surroundings ?? SURROUNDINGS);
          const situation: Situation = {
            locale,
            theme,
            screen: screen.name,
            modules: names,
            ...screen.situation,
          };
          try {
            await open(page, screen, situation);
          } catch (error) {
            // the other screens are looked at all the same
            expect.soft(String(error), screen.name).toBe('');
            continue;
          }
          await page.screenshot({
            path: join(PICTURES, SURROUNDINGS === 'browser' ? `${edition}-browser` : edition, `${width}-${theme}`, locale, `${screen.name}.png`),
          });
          // the letters beside the artists are for a mouse
          const minTarget = width >= 1024 ? 24 : 32;
          const problems = await page.evaluate(findLayoutProblems, { minTarget });
          expect.soft([...problems, ...messages.splice(0)], screen.name).toEqual([]);
        }
        for (const page of pages.values()) await page.close();
      });
    }
  }
}
