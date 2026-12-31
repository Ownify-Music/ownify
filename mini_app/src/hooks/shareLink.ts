import { shareURL } from '@telegram-apps/sdk-react';
import { useMe } from './useMe';

/** Telegram's own choice of a chat to send the link to. */
export function shareLink(url: string, text: string): void {
  if (shareURL.isAvailable()) {
    shareURL(url, text);
    return;
  }
  const query = new URLSearchParams({ url, text });
  window.open(`https://t.me/share/url?${query}`, '_blank', 'noopener');
}

/** A link to the bot: `/start` with the payload. */
export function botLink(username: string, payload: string): string {
  return `https://t.me/${username}?start=${payload}`;
}

/** The link that shares `payload`; `null` when nobody else could open it. */
export function useShareLink(payload: string): string | null {
  const { data: me } = useMe();
  return me?.several_people && me.bot_username ? botLink(me.bot_username, payload) : null;
}
