import { expect, test } from '@playwright/test';
import { coreAnswers } from './answers';
import { serve } from './server';

/** What works without a mouse: sheets, tabs, switches. */
test('the components work from the keyboard', async ({ page }) => {
  await serve(page, coreAnswers({ locale: 'en', theme: 'light', modules: [] }));
  await page.goto('/dev/components');
  const opener = page.getByRole('button', { name: /^Picker: one/ });
  await opener.focus();
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog', { name: 'Picker' });
  await expect(dialog).toBeVisible();

  // the focus stays inside the sheet however often Tab is pressed
  for (let step = 0; step < 12; step += 1) {
    await page.keyboard.press('Tab');
    const outside = await page.evaluate(() => {
      const focused = document.activeElement;
      return focused !== document.body && !focused?.closest('dialog');
    });
    expect(outside).toBe(false);
  }
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(opener).toBeFocused();

  const toggle = page.getByRole('switch', { name: 'Switch' }).first();
  await expect(toggle).toHaveAttribute('aria-checked', 'true');
  await toggle.focus();
  await page.keyboard.press('Space');
  await expect(toggle).toHaveAttribute('aria-checked', 'false');

  const slider = page.getByRole('slider', { name: 'Range' });
  await slider.focus();
  await page.keyboard.press('ArrowRight');
  await expect(slider).toHaveValue('35');
});

/** The filter by format opens the app's own list, not the one of the system. */
test('a value is chosen from the list of a field', async ({ page }) => {
  await serve(page, coreAnswers({ locale: 'en', theme: 'light', modules: [] }));
  await page.goto('/library');
  const field = page.getByRole('combobox').last();
  await field.focus();
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog');
  await expect(dialog.locator('[aria-pressed="true"]')).toHaveCount(1);
  await expect(dialog.getByRole('searchbox')).toHaveCount(0);
  await dialog.locator('[aria-pressed="false"]').first().click();
  await expect(dialog).toBeHidden();
  await expect(page).toHaveURL(/quality=hires/);
  await expect(field).toBeFocused();
});

/** Choosing albums: with modifiers, with Space; Esc ends it. */
test('albums are chosen without a mouse mode', async ({ page }) => {
  await serve(page, coreAnswers({ locale: 'en', theme: 'light', modules: [] }));
  await page.goto('/library');
  const cards = page.locator('main .album-grid a');
  const bar = page.getByRole('toolbar');
  await cards.nth(0).click({ modifiers: ['Control'] });
  await expect(bar).toContainText('Selected: 1');
  await cards.nth(3).click({ modifiers: ['Shift'] });
  await expect(bar).toContainText('Selected: 4');
  await cards.nth(1).focus();
  await page.keyboard.press('Space');
  await expect(cards.nth(1)).toHaveAttribute('aria-checked', 'false');
  await expect(bar).toContainText('Selected: 3');

  // Esc in the question closes the question only
  await bar.getByRole('button', { name: 'Delete' }).click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toBeHidden();
  await expect(bar).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(bar).toBeHidden();
  await expect(page).toHaveURL(/\/library$/);
});

/** Typed text is given up only on purpose, and then what was tapped opens. */
test('a term is changed in its place', async ({ page }) => {
  await serve(page, coreAnswers({ locale: 'en', theme: 'light', modules: [] }));
  await page.goto('/settings/glossary');
  const terms = page.locator('main ul').first();
  const original = page.getByLabel('Original');
  await terms.getByRole('button').first().click();
  await expect(original).toBeFocused();
  // untouched: another row opens at once
  await terms.getByRole('button', { name: /star/ }).click();
  await expect(original).toHaveValue('نجمة');
  await original.fill('changed');
  await page.keyboard.press('Escape');
  const question = page.getByRole('dialog');
  await expect(question).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(question).toBeHidden();
  await expect(original).toHaveValue('changed');

  await page.getByRole('button', { name: /In order/ }).click();
  await question.getByRole('button', { name: 'Discard' }).click();
  await expect(original).toHaveValue('Everything in its right place');
  await expect(page.getByLabel('Translation')).toHaveValue('All where it belongs');
  await page.getByRole('button', { name: 'Cancel' }).click();
  await expect(original).toBeHidden();
});
