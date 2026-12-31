/** Plays a whole track, with or without its voice; knows nothing of the page. */
import { SILENCE, whenReady, type Sound } from '../../hooks/sound';
import { SoundAddresses } from './soundAddresses';

export type Version = 'voice' | 'instrumental';

export interface SingState {
  playing: boolean;
  /** The sound is being fetched. */
  waiting: boolean;
  version: Version;
}

export class SingPlayer {
  private turn = 0;
  private state: SingState;
  private loaded: Version | null = null;
  private readonly addresses: SoundAddresses<Version>;
  // where the first sound begins, and where a change of the version goes on
  private from = 0;

  constructor(
    private readonly sound: Sound,
    /** The address of a version, fetched once. */
    fetchVersion: (version: Version) => Promise<string>,
    version: Version,
    private readonly onChange: (state: SingState) => void,
    private readonly onFail: (error: unknown) => void,
  ) {
    this.state = { playing: false, waiting: false, version };
    this.addresses = new SoundAddresses(fetchVersion);
    sound.addEventListener('ended', this.ended);
    // a call or the lock screen stops the sound, too
    sound.addEventListener('pause', this.paused);
  }

  /** In the track, ms. */
  get at(): number {
    return this.loaded === null || this.state.waiting
      ? this.from
      : this.sound.currentTime * 1000;
  }

  toggle(): void {
    if (this.state.playing || this.state.waiting) this.pause();
    else void this.play();
  }

  /** The same moment in the other version. */
  choose(version: Version): void {
    if (version === this.state.version) return;
    const sounding = this.state.playing || this.state.waiting;
    this.from = this.at;
    this.set({ version });
    if (sounding) void this.play();
  }

  seek(at: number): void {
    this.from = at;
    if (this.loaded === this.state.version && !this.state.waiting) {
      this.sound.currentTime = at / 1000;
    }
  }

  pause(): void {
    this.from = this.at;
    this.turn += 1;
    this.set({ playing: false, waiting: false });
    this.sound.pause();
  }

  /** The page is left: silent, and nobody is told. */
  dispose(): void {
    this.turn += 1;
    this.sound.removeEventListener('ended', this.ended);
    this.sound.removeEventListener('pause', this.paused);
    this.sound.pause();
    this.addresses.dispose();
  }

  private async play(): Promise<void> {
    const turn = ++this.turn;
    const { version } = this.state;
    try {
      if (this.loaded !== version) {
        this.set({ playing: false, waiting: true });
        // from here on the element holds something else
        this.loaded = null;
        let address = this.addresses.known(version);
        if (address === undefined) {
          // within the tap, or iOS stays silent later
          this.sound.src = SILENCE;
          this.sound.play().catch(() => undefined);
          address = await this.addresses.fetch(version);
          if (turn !== this.turn) return;
        }
        this.sound.src = address;
        await whenReady(this.sound);
        if (turn !== this.turn) return;
        this.sound.currentTime = this.from / 1000;
        this.loaded = version;
      }
      await this.sound.play();
      if (turn === this.turn) this.set({ playing: true, waiting: false });
    } catch (error) {
      if (turn !== this.turn) return;
      this.loaded = null;
      this.set({ playing: false, waiting: false });
      this.onFail(error);
    }
  }

  private readonly ended = (): void => {
    // the silence of the first tap ends, too
    if (this.state.waiting || this.loaded === null) return;
    this.seek(0);
    this.set({ playing: false });
  };

  private readonly paused = (): void => {
    if (this.state.playing) this.set({ playing: false });
  };

  private set(change: Partial<SingState>): void {
    this.state = { ...this.state, ...change };
    this.onChange(this.state);
  }
}
