import { expect, test } from '@playwright/test';
import { launch } from './launch';

test('an open page shows a request that began and ended elsewhere', async ({ page }) => {
  const stream = page.waitForResponse((answer) => answer.url().endsWith('/tma/events'));
  const problems = await launch(page, '/queue');
  expect((await stream).status()).toBe(200);
  const album = page.getByText(process.env.ALBUM!);
  await expect(album).toHaveCount(0);

  const scan = await page.request.post('/api/v1/tma/library/scan', {
    headers: { 'X-Telegram-Init-Data': process.env.LAUNCH_DATA! },
    data: {},
  });
  expect(scan.status()).toBe(202);
  // the finished ones are never asked for by themselves
  await expect(album.first()).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText('Completed').first()).toBeVisible({ timeout: 20_000 });
  expect(problems).toEqual([]);
});
