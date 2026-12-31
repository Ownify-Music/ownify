import { expect, test, type Page } from '@playwright/test';
import { coreAnswers } from './answers';
import { serve } from './server';

/** The side buttons of a mouse and the finger on a sheet. */

async function open(page: Page, path: string): Promise<void> {
  await serve(page, coreAnswers({ locale: 'en', theme: 'light', modules: [] }));
  await page.goto(path);
}

async function press(page: Page, button: 'back' | 'forward'): Promise<void> {
  const devtools = await page.context().newCDPSession(page);
  for (const type of ['mousePressed', 'mouseReleased'] as const) {
    await devtools.send('Input.dispatchMouseEvent', {
      type,
      button,
      x: 200,
      y: 200,
      clickCount: 1,
    });
  }
  await devtools.detach();
}

/** A finger from `from` down by `distance` in `ms`; the times are the events' own. */
async function swipe(
  page: Page,
  from: { x: number; y: number },
  distance: number,
  ms: number,
): Promise<void> {
  const devtools = await page.context().newCDPSession(page);
  const begun = Date.now() / 1000;
  const touch = (type: 'touchStart' | 'touchMove' | 'touchEnd', y: number, part: number) =>
    devtools.send('Input.dispatchTouchEvent', {
      type,
      timestamp: begun + (ms * part) / 1000,
      touchPoints: type === 'touchEnd' ? [] : [{ x: from.x, y }],
    });
  await touch('touchStart', from.y, 0);
  const steps = 10;
  for (let step = 1; step <= steps; step += 1) {
    await touch('touchMove', from.y + (distance * step) / steps, step / steps);
  }
  await touch('touchEnd', from.y + distance, 1);
  await devtools.detach();
}

test('the side buttons go one step at a time', async ({ page }) => {
  await open(page, '/library');
  await page.locator('main a[href="/library/album/al-2"]').first().click();
  await expect(page).toHaveURL(/\/library\/album\//);
  await page.getByRole('button', { name: 'More actions' }).click();
  const sheet = page.getByRole('dialog');
  await expect(sheet).toBeVisible();

  await press(page, 'forward');
  await expect(sheet).toBeVisible();
  await press(page, 'back');
  await expect(sheet).toBeHidden();
  await expect(page).toHaveURL(/\/library\/album\//);
  await press(page, 'back');
  await expect(page).toHaveURL(/\/library$/);
  // the first page of the visit: nothing is before it
  await press(page, 'back');
  await expect(page).toHaveURL(/\/library$/);
  await press(page, 'forward');
  await expect(page).toHaveURL(/\/library\/album\//);
});

test('back leads from a page opened by a link to its parent', async ({ page }) => {
  await open(page, '/queue/r-done');
  await expect(page.locator('main h1, main h2').first()).toBeVisible();
  await press(page, 'back');
  await expect(page).toHaveURL(/\/queue$/);
});

test.describe('a finger', () => {
  test.use({ hasTouch: true, viewport: { width: 375, height: 760 } });

  async function openSheet(page: Page) {
    await page.getByRole('button', { name: /^Picker: one/ }).click();
    const sheet = page.getByRole('dialog', { name: 'Picker' });
    await expect(sheet).toBeVisible();
    await page.waitForTimeout(250); // it has slid in
    const box = await sheet.boundingBox();
    if (!box) throw new Error('the sheet has no place');
    return { sheet, box, handle: { x: 150, y: box.y + 8 } };
  }

  test('closes a sheet far enough or quickly', async ({ page }) => {
    await open(page, '/dev/components');
    let { sheet, box, handle } = await openSheet(page);
    // a little and slowly: it returns
    await swipe(page, handle, box.height / 5, 600);
    await page.waitForTimeout(250);
    expect((await sheet.boundingBox())?.y).toBe(box.y);
    // up: nothing
    await swipe(page, { x: 150, y: box.y + 60 }, -50, 100);
    await expect(sheet).toBeVisible();

    await swipe(page, handle, box.height / 2, 600);
    await expect(sheet).toBeHidden();

    ({ sheet, box, handle } = await openSheet(page));
    await swipe(page, handle, 60, 50);
    await expect(sheet).toBeHidden();
  });

  test('scrolls the content of a sheet before it moves the sheet', async ({ page }) => {
    await open(page, '/settings');
    await page.getByRole('button', { name: /English/ }).first().click();
    const sheet = page.getByRole('dialog');
    await expect(sheet).toBeVisible();
    await page.waitForTimeout(250);
    const box = await sheet.boundingBox();
    if (!box) throw new Error('the sheet has no place');
    const content = sheet.locator('.overflow-y-auto').first();
    const middle = { x: 180, y: box.y + box.height / 2 };
    await content.evaluate((element) => element.scrollTo(0, 200));
    await swipe(page, middle, 120, 100);
    await expect(sheet).toBeVisible();
    // it glides on for a while
    await expect.poll(() => content.evaluate((element) => element.scrollTop)).toBe(0);
    await page.waitForTimeout(300);
    await swipe(page, middle, 250, 200);
    await expect(sheet).toBeHidden();
  });

  test('closes a sheet that does not move for who wants no movement', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await open(page, '/dev/components');
    const { sheet, box, handle } = await openSheet(page);
    const moved = page.evaluate(
      () =>
        new Promise<boolean>((resolve) => {
          const dialog = document.querySelector('dialog[open]') as HTMLElement;
          const watch = new MutationObserver(() => resolve(true));
          watch.observe(dialog, { attributes: true, attributeFilter: ['style'] });
          setTimeout(() => resolve(false), 900);
        }),
    );
    await swipe(page, handle, box.height / 2, 400);
    await expect(sheet).toBeHidden();
    expect(await moved).toBe(false);
  });
});

test('a dialog in the middle does not follow a finger', async ({ browser }) => {
  const context = await browser.newContext({
    hasTouch: true,
    viewport: { width: 1280, height: 800 },
  });
  const page = await context.newPage();
  await open(page, '/dev/components');
  await page.getByRole('button', { name: /^Picker: one/ }).click();
  const sheet = page.getByRole('dialog', { name: 'Picker' });
  const box = await sheet.boundingBox();
  if (!box) throw new Error('the dialog has no place');
  await swipe(page, { x: box.x + 150, y: box.y + 20 }, 200, 100);
  await expect(sheet).toBeVisible();
  await context.close();
});
