import { useTelegramContext } from '../providers/TelegramProvider';

/** The Telegram user the app was opened by, known before the server answers. */
export function useTmaUser() {
  return useTelegramContext().user;
}
