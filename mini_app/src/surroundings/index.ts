import { isTMA } from '@tma.js/sdk';
import { mockTelegram } from './mock';
import { startTelegram } from './telegram';

/** What the app runs in. A program of ours that shows it counts as a browser. */
export type Surroundings = 'telegram' | 'browser';

// The mock exists only in a development build: elsewhere this is `false` and
// its branch is removed. This value in the session storage shows the app as a
// browser does also there.
const MOCK_ENABLED = import.meta.env.DEV;
const DEV_CHOICE_KEY = 'ownify_dev_surroundings';

let current: Surroundings | null = null;
let mocked = false;

function find(): Surroundings {
  if (isTMA()) return 'telegram';
  if (!MOCK_ENABLED || sessionStorage.getItem(DEV_CHOICE_KEY) === 'browser') {
    return 'browser';
  }
  mocked = true;
  mockTelegram();
  return 'telegram';
}

/** Finds out where the app runs and gets it ready there, once per visit. */
export function startSurroundings(): Surroundings {
  if (current === null) {
    current = find();
    if (current === 'telegram') startTelegram();
  }
  return current;
}

/** Whether Telegram is only imitated. */
export function isMocked(): boolean {
  return mocked;
}
