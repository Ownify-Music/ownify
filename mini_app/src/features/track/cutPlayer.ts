/** Plays a part of a track to hear where to cut; knows nothing of the page. */
import { SILENCE, whenReady, type Sound } from '../../hooks/sound';
import { SoundAddresses } from './soundAddresses';

const TICK_MS = 40;

export interface Playing {
  /** What was asked to play: tells the buttons apart. */
  name: string;
  /** In the track, ms; `null` while it is being fetched. */
  at: number | null;
}

export class CutPlayer {
  // grows with every tap: what an earlier one still waits for is dropped
  private turn = 0;
  private timer: ReturnType<typeof setInterval> | undefined;
  /** The element holds the track. */
  private loaded = false;
  private readonly addresses: SoundAddresses<'track'>;

  constructor(
    private readonly sound: Sound,
    /** The address of the track, fetched once. */
    fetchTrack: () => Promise<string>,
    private readonly onChange: (playing: Playing | null) => void,
    private readonly onFail: (error: unknown) => void,
  ) {
    this.addresses = new SoundAddresses(fetchTrack);
  }

  /** Plays from `start` to `end`, both in ms. */
  async play(name: string, start: number, end: number): Promise<void> {
    this.halt();
    const turn = ++this.turn;
    this.onChange({ name, at: null });
    try {
      if (!this.loaded) {
        this.sound.src = SILENCE;
        this.sound.play().catch(() => undefined);
        const address = await this.addresses.fetch('track');
        if (turn !== this.turn) return;
        this.loaded = true;
        this.sound.src = address;
      }
      await whenReady(this.sound).catch((error) => {
        this.loaded = false;
        this.addresses.forget('track');
        throw error;
      });
      if (turn !== this.turn) return;
      this.sound.currentTime = start / 1000;
      await this.sound.play();
    } catch (error) {
      if (turn !== this.turn) return;
      this.stop();
      this.onFail(error);
      return;
    }
    if (turn !== this.turn) return;
    this.timer = setInterval(() => {
      const at = this.sound.currentTime * 1000;
      if (at >= end) this.stop();
      else this.onChange({ name, at });
    }, TICK_MS);
    this.sound.addEventListener('ended', this.stop);
  }

  readonly stop = (): void => {
    this.turn += 1;
    this.halt();
    this.onChange(null);
  };

  /** The page is left: silent, and nobody is told. */
  dispose(): void {
    this.turn += 1;
    this.halt();
    this.addresses.dispose();
  }

  private halt(): void {
    clearInterval(this.timer);
    this.sound.removeEventListener('ended', this.stop);
    this.sound.pause();
  }
}
