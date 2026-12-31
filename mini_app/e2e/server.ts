import type { Page, Route } from '@playwright/test';
import type { Answers } from './answers';

const REFUSALS: Record<number, string> = {
  401: 'auth_invalid',
  403: 'admin_only',
  502: 'navidrome_unavailable',
};
const API = '/api/v1/tma';

function cover(id: string): string {
  const hue = (Number(id.replace(/\D/g, '')) * 47 + 20) % 360;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300"><rect width="300" height="300" fill="hsl(${hue} 45% 45%)"/><circle cx="150" cy="150" r="70" fill="hsl(${hue + 60} 55% 60%)"/></svg>`;
}

async function answer(route: Route, answers: Answers): Promise<void> {
  const url = new URL(route.request().url());
  const path = url.pathname.slice(API.length);
  if (path === '/cover-art') {
    await route.fulfill({
      contentType: 'image/svg+xml',
      body: cover(url.searchParams.get('id') ?? ''),
    });
    return;
  }
  if (path === '/events') {
    // no stream here
    await route.fulfill({ status: 204 });
    return;
  }
  if (path === '/sign-in') {
    await route.fulfill({ status: 401, json: { code: 'code_invalid', detail: '' } });
    return;
  }
  const body = answers[path];
  if (body === undefined) throw new Error(`no answer for ${path}`);
  await (typeof body === 'number'
    ? route.fulfill({ status: body, json: { code: REFUSALS[body], detail: '' } })
    : route.fulfill({ json: body }));
}

/** Answers the page's requests instead of a server. */
export async function serve(page: Page, answers: Answers): Promise<void> {
  await page.unrouteAll({ behavior: 'ignoreErrors' });
  await page.route(`**${API}/**`, (route) => answer(route, answers));
}
