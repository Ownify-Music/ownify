import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Sound } from '../../hooks/sound';
import { CutPlayer, type Playing } from './cutPlayer';

class FakeSound implements Sound {
  src = '';
  currentTime = 0;
  readyState = 1;
  sounding = false;
  played: string[] = [];
  listeners = new Map<string, () => void>();
  play = () => {
    this.sounding = true;
    this.played.push(this.src);
    return Promise.resolve();
  };
  pause = () => {
    this.sounding = false;
  };
  addEventListener = (event: string, listener: () => void) =>
    void this.listeners.set(event, listener);
  removeEventListener = (event: string) => void this.listeners.delete(event);
}

function setUp(fetchTrack = () => Promise.resolve('blob:track')) {
  const sound = new FakeSound();
  const shown: (Playing | null)[] = [];
  const failures: unknown[] = [];
  const asked = vi.fn(fetchTrack);
  const player = new CutPlayer(
    sound,
    asked,
    (playing) => shown.push(playing),
    (error) => failures.push(error),
  );
  return { sound, shown, failures, asked, player };
}

describe('listening to the part that stays', () => {
  beforeEach(() => void vi.useFakeTimers());
  afterEach(() => void vi.useRealTimers());

  it('plays within the tap, then only the part', async () => {
    const { sound, shown, asked, player } = setUp();
    const started = player.play('part', 5000, 9000);
    expect(sound.played[0]).toMatch(/^data:audio/);
    await started;
    expect(sound.played[1]).toBe('blob:track');
    expect(sound.currentTime).toBe(5);

    sound.currentTime = 7;
    vi.advanceTimersByTime(50);
    expect(shown.at(-1)).toEqual({ name: 'part', at: 7000 });
    sound.currentTime = 9.01;
    vi.advanceTimersByTime(50);
    expect(shown.at(-1)).toBeNull();
    expect(sound.sounding).toBe(false);

    await player.play('end', 1000, 9000);
    expect(asked).toHaveBeenCalledTimes(1);
  });

  it('forgets a track that comes after "stop"', async () => {
    let arrive: (address: string) => void = () => undefined;
    const { sound, player } = setUp(() => new Promise((resolve) => (arrive = resolve)));
    const started = player.play('part', 0, 9000);
    player.stop();
    arrive('blob:track');
    await started;
    expect(sound.sounding).toBe(false);
    expect(sound.played).toHaveLength(1);
  });

  it('waits for the track it has asked for already', async () => {
    let arrive: (address: string) => void = () => undefined;
    const { sound, asked, player } = setUp(
      () => new Promise((resolve) => (arrive = resolve)),
    );
    void player.play('part', 0, 9000);
    const second = player.play('end', 4000, 9000);
    arrive('blob:track');
    await second;
    expect(asked).toHaveBeenCalledTimes(1);
    expect([sound.src, sound.currentTime]).toEqual(['blob:track', 4]);
  });

  it('lets a track go that comes after the page was left', async () => {
    const revoked = vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => undefined);
    let arrive: (address: string) => void = () => undefined;
    const { player } = setUp(() => new Promise((resolve) => (arrive = resolve)));
    const started = player.play('part', 0, 9000);
    player.dispose();
    arrive('blob:track');
    await started;
    expect(revoked.mock.calls).toEqual([['blob:track']]);
    revoked.mockRestore();
  });

  it('tells of a failure and tries again', async () => {
    const { sound, shown, failures, asked, player } = setUp();
    asked.mockRejectedValueOnce(new Error('x'));
    await player.play('part', 0, 9000);
    expect([failures.length, shown.at(-1)]).toEqual([1, null]);

    sound.readyState = 0;
    const started = player.play('part', 0, 9000);
    await Promise.resolve();
    await Promise.resolve();
    sound.listeners.get('error')?.();
    await started;
    expect(failures).toHaveLength(2);
  });
});
