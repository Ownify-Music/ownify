import { openLink } from '@telegram-apps/sdk-react';

/** Opens a page beside the app: in the browser, not in the app's own window. */
export function openExternal(url: string): void {
  if (openLink.isAvailable()) openLink(url);
  else window.open(url, '_blank', 'noopener');
}
