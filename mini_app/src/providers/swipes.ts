import { swipeBehavior } from '@telegram-apps/sdk-react';

/**
 * Telegram closes a Mini App at a swipe down anywhere on the page: a finger
 * that meant to scroll or to put a sheet away closed everything. Without it
 * the header of Telegram still closes the app. Clients older than Mini Apps
 * 7.7 cannot switch it off.
 */
export function keepOpenOnSwipes(): void {
  try {
    if (swipeBehavior.mount.isAvailable()) swipeBehavior.mount();
    if (swipeBehavior.disableVertical.isAvailable()) swipeBehavior.disableVertical();
  } catch {
    // outside Telegram
  }
}
