import { openLink } from '@tma.js/sdk';

/** Opens a page beside the app: in the browser, not in the app's own window. */
export function openExternal(url: string): void {
  if (openLink.isSupported()) openLink(url);
  else window.open(url, '_blank', 'noopener');
}
