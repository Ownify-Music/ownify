import { expect, test } from '@playwright/test';
import { coreAnswers, type Situation } from './answers';
import { serve } from './server';

/** What pages do while something is typed, saved or awaited. */
const PLAIN: Situation = { locale: 'en', theme: 'light', modules: [] };

test('another artist or language asks before a typed term is lost', async ({ page }) => {
  await serve(page, coreAnswers(PLAIN));
  await page.goto('/settings/glossary');
  await page.getByRole('button', { name: /star/ }).click();
  const original = page.getByLabel('Original');
  await original.fill('typed');

  const pickGerman = async () => {
    await page.getByRole('button', { name: 'Portuguese' }).click();
    await page.getByRole('dialog').getByRole('button', { name: 'German' }).click();
  };
  await pickGerman();
  const question = page.getByRole('dialog');
  await question.getByRole('button', { name: 'Cancel' }).click();
  await expect(original).toHaveValue('typed');
  await expect(page).not.toHaveURL(/language/);

  await pickGerman();
  await question.getByRole('button', { name: 'Discard' }).click();
  await expect(page).toHaveURL(/language=de/);
  await expect(original).toBeHidden();
});

test('the page of an album goes with the album, however impatient one is', async ({ page }) => {
  const answers = coreAnswers(PLAIN);
  await serve(page, answers);
  let finish: () => void = () => undefined;
  const finished = new Promise<void>((resolve) => (finish = resolve));
  await page.route('**/library/delete', async (route) => {
    await finished;
    await route.fulfill({
      json: { ...(answers['/library/delete/preview'] as object), failed: [] },
    });
  });
  await page.goto('/library/album/al-2');
  await page.getByRole('button', { name: 'More actions' }).click();
  await page.getByRole('button', { name: /^Delete/ }).click();
  const question = page.getByRole('dialog');
  await question.getByRole('button', { name: 'Delete' }).click();
  await expect(question.getByRole('button', { name: 'Delete' })).toBeDisabled();
  // the browser itself closes a dialog at the second one
  await page.keyboard.press('Escape');
  await page.keyboard.press('Escape');
  await question.getByRole('button', { name: 'Cancel' }).click();
  await expect(question).toBeVisible();
  finish();
  await expect(page).toHaveURL(/\/library$/);
});

test('an action of a module tells its end after its sheet is closed', async ({ page }) => {
  const answers = coreAnswers({ ...PLAIN, containers: 'many' });
  await serve(page, answers);
  await page.goto('/queue/r-done');
  await page.locator('main button:has(svg.lucide-puzzle)').click();
  const sheet = page.getByRole('dialog');
  await sheet.getByRole('button', { name: 'Similar tracks' }).click();
  await expect(sheet.getByRole('progressbar')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(sheet).toBeHidden();
  answers['/extension-jobs/job-1'] = {
    ...(answers['/extension-jobs/job-1'] as object),
    state: 'done',
    message: 'Nine tracks were found',
  };
  await expect(page.getByText('Nine tracks were found')).toBeVisible();
});

test('a scan tells its result on whatever page is open by then', async ({ page }) => {
  const answers: Record<string, unknown> = {
    ...coreAnswers({ ...PLAIN, library: 'empty' }),
    '/library/scan': { running: true, last: null },
  };
  await serve(page, answers);
  await page.goto('/library');
  await page.getByRole('button', { name: 'Scan library' }).first().click();
  await page.getByRole('link', { name: 'Home' }).click();
  await expect(page).toHaveURL(/\/$/);
  const last = { registered: 3, settling: 0, albums: [], finished_at: null };
  answers['/library/scan'] = { running: false, last };
  answers['/genres'] = { items: [{ name: 'Fado', albums: 3, tracks: 30 }] };
  await expect(page.getByRole('status').filter({ hasText: '3' })).toBeVisible();
  // what the page of albums had read before is not kept
  await page.getByRole('link', { name: 'Library', exact: true }).first().click();
  await page.getByRole('combobox', { name: 'Genre' }).click();
  await expect(page.getByRole('dialog').getByRole('button', { name: /Fado/ })).toBeVisible();
});

test('a slider is saved once, and goes back when that is refused', async ({ page }) => {
  await serve(page, coreAnswers({ ...PLAIN, containers: 'many' }));
  let refused = 0;
  await page.route('**/remote-extensions/*/settings', async (route) => {
    refused += 1;
    await route.fulfill({ status: 502, json: { code: 'unexpected', detail: '' } });
  });
  await page.goto('/settings');
  const slider = page.locator('main').getByRole('slider').first();
  const value = await slider.inputValue();
  await slider.press('ArrowLeft');
  await expect.poll(() => refused).toBe(1);
  await expect(slider).toHaveValue(value);
  await slider.blur();
  await page.waitForTimeout(300);
  expect(refused).toBe(1);
});

test('the limits of a person can be asked for again', async ({ page }) => {
  const answers = coreAnswers(PLAIN);
  const settings = answers['/server-settings'];
  answers['/server-settings'] = 502;
  await serve(page, answers);
  await page.goto('/settings/people');
  await page.getByRole('button', { name: 'Limits' }).first().click();
  const sheet = page.getByRole('dialog');
  const again = sheet.getByRole('button', { name: 'Retry' });
  await expect(again).toBeVisible();
  answers['/server-settings'] = settings;
  await again.click();
  await expect(sheet.getByRole('combobox').first()).toBeVisible();
});

test('a browser signs in with a code and stays on its page', async ({ page }) => {
  await page.addInitScript(() =>
    sessionStorage.setItem('ownify_dev_surroundings', 'browser'),
  );
  const answers = coreAnswers(PLAIN);
  await serve(page, Object.fromEntries(Object.keys(answers).map((path) => [path, 401])));
  await page.goto('/settings/devices');
  await page.getByLabel('Code').fill('abcd efgh');

  let sent: unknown;
  let ownPage: string | undefined;
  await serve(page, answers);
  await page.route('**/sign-in', async (route) => {
    sent = route.request().postDataJSON();
    ownPage = route.request().headers()['x-ownify-app'];
    await route.fulfill({ status: 204 });
  });
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByText('Firefox on Linux')).toBeVisible();
  await expect(page).toHaveURL(/\/settings\/devices$/);
  expect(sent).toMatchObject({ code: 'abcd efgh', kind: 'browser' });
  expect((sent as { name: string }).name).toContain('Chrome');
  expect(ownPage).toBe('1');
  await expect(page.getByRole('button', { name: 'Add a device' })).toHaveCount(0);
});

test('the sheet with a code goes away once the code is used', async ({ page }) => {
  const answers = coreAnswers(PLAIN);
  const { items } = answers['/devices'] as { items: { id: string; name: string }[] };
  answers['/devices'] = { items: items.slice(1) };
  await serve(page, answers);
  await page.goto('/settings/devices');
  await page.getByRole('button', { name: 'Add a device' }).click();
  await expect(page.getByText('K7MW-Q4RD')).toBeVisible();
  answers['/devices'] = { items };
  await expect(page.getByText('Signed in: Firefox on Linux')).toBeVisible();
  await expect(page.getByRole('dialog')).toHaveCount(0);
});
