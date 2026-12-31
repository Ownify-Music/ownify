import { backButton } from '@tma.js/sdk';

/** Whether the surroundings draw a back button around the app. */
export function hasBackButton(): boolean {
  return backButton.isSupported();
}

/** Shows Telegram's back button until the returned function is called. */
export function showBackButton(onClick: () => void): () => void {
  try {
    backButton.show();
  } catch {
    return () => undefined;
  }
  const off = backButton.onClick(onClick);
  return () => {
    off();
    try {
      backButton.hide();
    } catch {
      // the client went away
    }
  };
}
