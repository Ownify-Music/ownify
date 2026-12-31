import { beforeEach, describe, expect, it, vi } from 'vitest';
import { SILENCE } from '../../hooks/sound';
import { PreviewPlayer, type Playing, type Sound } from './player';

class FakeSound implements Sound {
  src = '';
  currentTime = 0;
  duration = 30;
  played: string[] = [];
  broken = new Set<string>();
  pause = vi.fn();
  private listeners = new Map<string, () => void>();

  play = () => {
    this.played.push(this.src);
    return this.broken.has(this.src)
      ? Promise.reject(new Error('expired'))
      : Promise.resolve();
  };
  addEventListener = (event: string, listener: () => void) => {
    this.listeners.set(event, listener);
  };
  removeEventListener = (event: string) => {
    this.listeners.delete(event);
  };
  fire(event: string) {
    this.listeners.get(event)?.();
  }
}

let sound: FakeSound;
let shown: Playing | null;
let failures: string[];
const player = (ask: (id: string) => Promise<string | null>) =>
  new PreviewPlayer(
    sound,
    ask,
    (playing) => {
      shown = playing;
    },
    (failure) => failures.push(failure),
  );

beforeEach(() => {
  sound = new FakeSound();
  shown = null;
  failures = [];
});

describe('the player of previews', () => {
  it('makes a sound within the tap and the preview after it', async () => {
    const started = player(async (id) => `url-${id}`).toggle('a');

    expect(sound.played).toEqual([SILENCE]);
    expect(shown).toEqual({ id: 'a', phase: 'loading', progress: 0 });
    await started;

    expect(sound.played).toEqual([SILENCE, 'url-a']);
    expect(shown?.phase).toBe('playing');
    sound.currentTime = 15;
    sound.fire('timeupdate');
    expect(shown?.progress).toBe(50);
    sound.fire('ended');
    expect(shown).toBeNull();
  });

  it('does not take the end of the silence for the end of the preview', async () => {
    const started = player(async (id) => id).toggle('a');
    sound.fire('ended');
    expect(shown?.id).toBe('a');
    await started;
  });

  it('stops at a second tap', async () => {
    const one = player(async (id) => id);
    await one.toggle('a');
    await one.toggle('a');
    expect(shown).toBeNull();
    expect(sound.pause).toHaveBeenCalled();
  });

  it('forgets the first of two quick taps', async () => {
    const answers: Record<string, (url: string) => void> = {};
    const one = player((id) => new Promise((resolve) => (answers[id] = resolve)));
    const first = one.toggle('a');
    const second = one.toggle('b');
    answers.b('url-b');
    await second;
    answers.a('url-a');
    await first;

    expect(sound.played).not.toContain('url-a');
    expect(shown).toMatchObject({ id: 'b', phase: 'playing' });
  });

  it('asks for a fresh address once when the first does not play', async () => {
    const urls = ['old', 'fresh'];
    sound.broken.add('old');
    await player(async () => urls.shift() ?? null).toggle('a');

    expect(shown?.phase).toBe('playing');
    expect(failures).toEqual([]);
  });

  it('gives up after that', async () => {
    sound.broken.add('old');
    const ask = vi.fn(async () => 'old');
    await player(ask).toggle('a');

    expect(ask).toHaveBeenCalledTimes(2);
    expect(failures).toEqual(['blocked']);
    expect(shown).toBeNull();
  });

  it('says when there is no preview or no answer', async () => {
    await player(async () => null).toggle('a');
    await player(() => Promise.reject(new Error('down'))).toggle('b');
    expect(failures).toEqual(['missing', 'blocked']);
  });

  it('is silent once the page is left', async () => {
    let answer: (url: string) => void = () => undefined;
    const one = player(() => new Promise((resolve) => (answer = resolve)));
    const started = one.toggle('a');
    one.dispose();
    answer('url-a');
    await started;
    expect(sound.played).toEqual([SILENCE]);
  });
});
