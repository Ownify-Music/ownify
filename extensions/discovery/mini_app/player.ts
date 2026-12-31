/** Plays one preview at a time; knows nothing of the page. */
import { SILENCE } from '../../hooks/sound';

/** The part of an `<audio>` element the player uses. */
export interface Sound {
  src: string;
  currentTime: number;
  readonly duration: number;
  play: () => Promise<void>;
  pause: () => void;
  addEventListener: (event: 'timeupdate' | 'ended', listener: () => void) => void;
  removeEventListener: (event: 'timeupdate' | 'ended', listener: () => void) => void;
}

export interface Playing {
  id: string;
  phase: 'loading' | 'playing';
  /** Percent. */
  progress: number;
}

export type Failure = 'missing' | 'blocked';

const ATTEMPTS = 2;

export class PreviewPlayer {
  private playing: Playing | null = null;
  // grows with every tap: what an earlier one still waits for is dropped
  private turn = 0;

  constructor(
    private readonly sound: Sound,
    /** A fresh address of the preview; `null` when there is none. */
    private readonly ask: (id: string) => Promise<string | null>,
    private readonly onChange: (playing: Playing | null) => void,
    private readonly onFail: (failure: Failure, error?: unknown) => void,
  ) {
    sound.addEventListener('timeupdate', this.advance);
    sound.addEventListener('ended', this.end);
  }

  /** Starts the preview, or stops it when it is the one that plays. */
  async toggle(id: string): Promise<void> {
    if (this.playing?.id === id) {
      this.stop();
      return;
    }
    const turn = ++this.turn;
    this.show({ id, phase: 'loading', progress: 0 });
    this.sound.pause();
    this.sound.src = SILENCE;
    this.sound.play().catch(() => undefined);
    for (let attempt = 1; attempt <= ATTEMPTS; attempt += 1) {
      let url: string | null;
      try {
        url = await this.ask(id);
      } catch (error) {
        if (turn === this.turn) this.fail('blocked', error);
        return;
      }
      if (turn !== this.turn) return;
      if (!url) {
        this.fail('missing');
        return;
      }
      this.sound.src = url;
      try {
        await this.sound.play();
      } catch {
        if (turn !== this.turn) return;
        // the address may have expired on its way
        continue;
      }
      if (turn === this.turn) this.show({ id, phase: 'playing', progress: 0 });
      return;
    }
    this.fail('blocked');
  }

  stop(): void {
    this.turn += 1;
    this.sound.pause();
    this.show(null);
  }

  /** The page is left. */
  dispose(): void {
    this.sound.removeEventListener('timeupdate', this.advance);
    this.sound.removeEventListener('ended', this.end);
    this.turn += 1;
    this.sound.pause();
    this.playing = null;
  }

  private fail(failure: Failure, error?: unknown): void {
    this.stop();
    this.onFail(failure, error);
  }

  private show(playing: Playing | null): void {
    this.playing = playing;
    this.onChange(playing);
  }

  private readonly advance = (): void => {
    const { currentTime, duration } = this.sound;
    if (this.playing?.phase !== 'playing' || !(duration > 0)) return;
    this.show({ ...this.playing, progress: (currentTime / duration) * 100 });
  };

  private readonly end = (): void => {
    // the silence ends as well
    if (this.playing?.phase === 'playing') this.show(null);
  };
}
