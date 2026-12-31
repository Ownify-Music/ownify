import { expect, test } from '@playwright/test';
import { launch } from './launch';

const ALBUM = process.env.ALBUM ?? '';

test('an album is found, opened and shows its translation', async ({ page }) => {
  const problems = await launch(page);
  await page.getByRole('link', { name: 'Search', exact: true }).click();
  await page.getByRole('search').getByRole('textbox').fill(ALBUM);
  await page.getByRole('link', { name: new RegExp(ALBUM) }).first().click();
  await expect(page.getByRole('heading', { name: ALBUM })).toBeVisible();
  await page.getByText('River', { exact: true }).click();
  await expect(page.getByText('Утро приходит через тихую реку')).toBeVisible();
  expect(problems).toEqual([]);
});

test('a setting is kept', async ({ page }) => {
  const problems = await launch(page, '/settings');
  await page.getByRole('button', { name: 'Dark' }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  // this device forgets it, the server does not
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.getByRole('button', { name: 'Dark' })).toHaveAttribute(
    'aria-pressed',
    'true',
  );
  expect(problems).toEqual([]);
});

test('without launch data nothing is shown', async ({ page }) => {
  await page.goto('/');
  // nor can anybody sign in where the way is not encrypted
  await expect(page.getByText('https://')).toBeVisible();
  await expect(page.getByRole('textbox')).toHaveCount(0);
  await expect(page.getByText(ALBUM)).toHaveCount(0);
});
