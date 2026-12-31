import { connect, createServer, type Server } from 'node:net';
import { expect, test } from '@playwright/test';

/**
 * A browser outside Telegram. It keeps a session only on HTTPS or on its own
 * computer, so the gateway is brought there.
 */
const PORT = 8080;
const HOME = `http://localhost:${PORT}`;
let door: Server;

test.beforeAll(async () => {
  door = createServer((client) => {
    const gateway = connect(80, 'gateway');
    client.pipe(gateway).pipe(client);
    client.on('error', () => gateway.destroy());
    gateway.on('error', () => client.destroy());
  });
  await new Promise<void>((resolve) => door.listen(PORT, resolve));
});

test.afterAll(() => door.close());

test('signs in with a code and stays signed in', async ({ page, context }) => {
  await page.goto(`${HOME}/settings/devices`);
  await page.getByLabel('Code').fill('AAAA-AAAA');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByRole('alert')).toContainText('wrong');

  await page.getByLabel('Code').fill(process.env.CODE!);
  await page.getByLabel('Name of this device').fill(process.env.DEVICE!);
  await page.getByRole('button', { name: 'Sign in' }).click();
  const list = page.getByRole('heading', { name: 'Devices' });
  await expect(list).toBeVisible();
  await expect(page.getByText(process.env.DEVICE!)).toBeVisible();

  const [cookie] = await context.cookies(`${HOME}/api/v1/tma/me`);
  expect(cookie).toMatchObject({ httpOnly: true, sameSite: 'Strict' });
  await page.reload();
  await expect(list).toBeVisible();

  if (process.env.LEAVE === 'yes') {
    await page.goto(`${HOME}/settings`);
    await page.getByRole('button', { name: 'Sign out' }).click();
    await expect(page.getByLabel('Code')).toBeVisible();
    expect(await context.cookies(`${HOME}/api/v1/tma/me`)).toEqual([]);
  }
});
