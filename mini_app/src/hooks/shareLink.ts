import { useMe } from './useMe';

/** A link to the bot: `/start` with the payload. */
export function botLink(username: string, payload: string): string {
  return `https://t.me/${username}?start=${payload}`;
}

/** The link that shares `payload`; `null` when nobody else could open it. */
export function useShareLink(payload: string): string | null {
  const { data: me } = useMe();
  return me?.several_people && me.bot_username ? botLink(me.bot_username, payload) : null;
}
