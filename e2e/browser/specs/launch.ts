import { expect, type Page } from '@playwright/test';

/** Open a page of the Mini App with the launch data of the person. */
export async function launch(page: Page, path = '/'): Promise<string[]> {
  const problems: string[] = [];
  page.on('pageerror', (error) => problems.push(error.message));
  page.on('response', (response) => {
    if (response.status() >= 500) problems.push(`${response.status()} ${response.url()}`);
  });
  const params = new URLSearchParams({
    tgWebAppData: process.env.LAUNCH_DATA ?? '',
    tgWebAppVersion: '8.0',
    tgWebAppPlatform: 'ios',
    tgWebAppThemeParams: '{}',
  });
  await page.goto(`${path}#${params}`);
  await expect(page.locator('main')).toBeVisible();
  return problems;
}
