import { miniApp } from '@tma.js/sdk';

/** The header and the background Telegram or a browser draws around the app. */
export function paintChrome(header: string, background: string): void {
  document.querySelector('meta[name=theme-color]')?.setAttribute('content', header);
  try {
    if (header && miniApp.setHeaderColor.supports('rgb')) miniApp.setHeaderColor(header);
    if (background && miniApp.setBgColor.isSupported()) miniApp.setBgColor(background);
  } catch {
    // an old client: the page itself is still painted
  }
}
