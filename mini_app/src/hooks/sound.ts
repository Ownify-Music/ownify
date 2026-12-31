/** The part of an `<audio>` element a player uses. */
export interface Sound {
  src: string;
  currentTime: number;
  readonly readyState: number;
  play: () => Promise<void>;
  pause: () => void;
  addEventListener: (event: string, listener: () => void) => void;
  removeEventListener: (event: string, listener: () => void) => void;
}

// Two silent samples. iOS lets an element sound only after a tap, and the
// sound itself arrives later than that: this is played within the tap
export const SILENCE =
  'data:audio/wav;base64,UklGRigAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQQAAAAAAAAA';

const HAVE_METADATA = 1;

/** Waits until the length is known; Safari ignores a position set before. */
export function whenReady(sound: Sound): Promise<void> {
  if (sound.readyState >= HAVE_METADATA) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const settle = (done: () => void) => () => {
      sound.removeEventListener('loadedmetadata', known);
      sound.removeEventListener('error', failed);
      done();
    };
    const known = settle(resolve);
    const failed = settle(() => reject(new Error('the track cannot be played')));
    sound.addEventListener('loadedmetadata', known);
    sound.addEventListener('error', failed);
  });
}
