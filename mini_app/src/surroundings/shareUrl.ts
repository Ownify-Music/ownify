import { shareURL } from '@tma.js/sdk';

/**
 * A choice of where to send the link: Telegram's own chats, else what the
 * system offers, else Telegram in a browser.
 */
export function shareUrl(url: string, text: string): void {
  if (shareURL.isSupported()) {
    shareURL(url, text);
    return;
  }
  if (navigator.share) {
    // it may be put away without a choice
    navigator.share({ url, text }).catch(() => undefined);
    return;
  }
  const query = new URLSearchParams({ url, text });
  window.open(`https://t.me/share/url?${query}`, '_blank', 'noopener');
}
