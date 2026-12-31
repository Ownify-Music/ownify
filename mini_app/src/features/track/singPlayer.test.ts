import { describe, expect, it, vi } from 'vitest';
import type { Sound } from '../../hooks/sound';
import { SingPlayer, type SingState, type Version } from './singPlayer';

class FakeSound implements Sound {
  src = '';
  currentTime = 0;
  readyState = 1;
  sounding = false;
  listeners = new Map<string, () => void>();
  play = () => {
    this.sounding = true;
    return Promise.resolve();
  };
  pause = () => {
    this.sounding = false;
    this.listeners.get('pause')?.();
  };
  addEventListener = (event: string, listener: () => void) =>
    void this.listeners.set(event, listener);
  removeEventListener = (event: string) => void this.listeners.delete(event);
}

function setUp(fetchVersion = (version: Version) => Promise.resolve(`blob:${version}`)) {
  const sound = new FakeSound();
  const states: SingState[] = [];
  const failures: unknown[] = [];
  const asked = vi.fn(fetchVersion);
  const player = new SingPlayer(
    sound,
    asked,
    'instrumental',
    (state) => states.push(state),
    (error) => failures.push(error),
  );
  const settled = () => new Promise((resolve) => setTimeout(resolve));
  return { sound, states, failures, asked, player, settled };
}

describe('singing along', () => {
  it('begins at the chosen moment, within the tap', async () => {
    const { sound, states, player, settled } = setUp();
    player.seek(7000);
    expect(player.at).toBe(7000);
    player.toggle();
    expect(sound.src).toMatch(/^data:audio/);
    expect(states.at(-1)).toMatchObject({ waiting: true, playing: false });
    await settled();
    expect(sound.src).toBe('blob:instrumental');
    expect(sound.currentTime).toBe(7);
    expect(states.at(-1)).toMatchObject({ waiting: false, playing: true });
  });

  it('goes on at the same moment in the other version', async () => {
    const { sound, asked, player, settled } = setUp();
    player.toggle();
    await settled();
    sound.currentTime = 42;
    player.choose('voice');
    expect(player.at).toBe(42_000);
    await settled();
    expect([sound.src, sound.currentTime, sound.sounding]).toEqual([
      'blob:voice', 42, true,
    ]);
    player.toggle();
    player.choose('instrumental');
    await settled();
    expect(sound.sounding).toBe(false);
    player.toggle();
    await settled();
    expect(sound.src).toBe('blob:instrumental');
    expect(asked).toHaveBeenCalledTimes(2);
  });

  it('returns to the first version before the other one has come', async () => {
    let arrive: (address: string) => void = () => undefined;
    const { sound, states, player, settled } = setUp((version) =>
      version === 'voice'
        ? new Promise((resolve) => (arrive = resolve))
        : Promise.resolve('blob:instrumental'),
    );
    player.toggle();
    await settled();
    sound.currentTime = 42;
    player.choose('voice');
    player.choose('instrumental');
    await settled();
    arrive('blob:voice');
    await settled();
    expect([sound.src, sound.currentTime]).toEqual(['blob:instrumental', 42]);
    expect(states.at(-1)).toMatchObject({ playing: true, version: 'instrumental' });
  });

  it('lets every version go with the page, also one that comes later', async () => {
    const revoked = vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => undefined);
    let arrive: (address: string) => void = () => undefined;
    const { asked, player, settled } = setUp((version) =>
      version === 'voice'
        ? new Promise((resolve) => (arrive = resolve))
        : Promise.resolve('blob:instrumental'),
    );
    player.toggle();
    await settled();
    player.choose('voice');
    player.toggle();
    player.toggle();
    expect(asked).toHaveBeenCalledTimes(2);
    player.dispose();
    arrive('blob:voice');
    await settled();
    expect(revoked.mock.calls).toEqual([['blob:instrumental'], ['blob:voice']]);
    revoked.mockRestore();
  });

  it('is stopped while it is fetched', async () => {
    const { sound, states, player, settled } = setUp();
    player.toggle();
    player.toggle();
    await settled();
    expect(sound.sounding).toBe(false);
    expect(states.at(-1)).toMatchObject({ waiting: false, playing: false });
    player.toggle();
    await settled();
    expect(sound.src).toBe('blob:instrumental');
  });

  it('notices what others stop, and begins anew after the end', async () => {
    const { sound, states, player, settled } = setUp();
    player.toggle();
    await settled();
    sound.pause();
    expect(states.at(-1)?.playing).toBe(false);
    player.toggle();
    await settled();
    sound.currentTime = 90;
    sound.listeners.get('ended')?.();
    expect(player.at).toBe(0);
    expect(states.at(-1)?.playing).toBe(false);
  });

  it('says that it failed, once left it does not', async () => {
    const { failures, states, player, settled } = setUp(() => Promise.reject(new Error('x')));
    player.toggle();
    await settled();
    expect(failures).toHaveLength(1);
    expect(states.at(-1)?.playing).toBe(false);
    player.toggle();
    player.dispose();
    await settled();
    expect(failures).toHaveLength(1);
  });
});
