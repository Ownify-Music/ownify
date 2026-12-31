/**
 * The addresses of sounds held in memory: each is fetched once, and all of
 * them are let go together, also those that come later than that.
 */
export class SoundAddresses<Name extends string> {
  private readonly ready = new Map<Name, string>();
  private readonly awaited = new Map<Name, Promise<string>>();
  private disposed = false;

  constructor(private readonly fetchSound: (name: Name) => Promise<string>) {}

  /** The address, unless it is still to be fetched. */
  known(name: Name): string | undefined {
    return this.ready.get(name);
  }

  /** Fetches it, or waits for the fetch that runs already; a failed one is forgotten. */
  fetch(name: Name): Promise<string> {
    let sound = this.awaited.get(name);
    if (!sound) {
      sound = this.keep(name);
      this.awaited.set(name, sound);
    }
    return sound;
  }

  /** The sound cannot be played: the next time it is fetched anew. */
  forget(name: Name): void {
    const address = this.ready.get(name);
    if (address !== undefined) URL.revokeObjectURL(address);
    this.ready.delete(name);
  }

  dispose(): void {
    this.disposed = true;
    this.ready.forEach((address) => URL.revokeObjectURL(address));
    this.ready.clear();
  }

  private async keep(name: Name): Promise<string> {
    try {
      const address = await this.fetchSound(name);
      if (this.disposed) URL.revokeObjectURL(address);
      else this.ready.set(name, address);
      return address;
    } finally {
      this.awaited.delete(name);
    }
  }
}
