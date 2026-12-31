import { useEffect, useRef, useState } from 'react';
import { tmaBlob } from '../../api/client';
import { trackQuery } from './hooks';
import { SingPlayer, type SingState, type Version } from './singPlayer';

/** The sound of the page and where it is, read before every picture. */
export function useSinging(
  trackId: string,
  instrumental: boolean,
  onFail: (error: unknown) => void,
) {
  const [state, setState] = useState<SingState>({
    playing: false,
    waiting: false,
    version: instrumental ? 'instrumental' : 'voice',
  });
  const [at, setAt] = useState(0);
  const player = useRef<SingPlayer | null>(null);
  const failed = useRef(onFail);
  failed.current = onFail;
  const first = useRef(state.version);

  useEffect(
    () => () => {
      player.current?.dispose();
      player.current = null;
    },
    [trackId],
  );
  useEffect(() => {
    if (!state.playing) return;
    let frame = requestAnimationFrame(function tick() {
      setAt(player.current?.at ?? 0);
      frame = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(frame);
  }, [state.playing]);

  const ready = () =>
    (player.current ??= new SingPlayer(
      new Audio(),
      async (version) => {
        const query = version === 'instrumental' ? '?instrumental=true' : '';
        const path = `${trackQuery(trackId)}/listen${query}`;
        return URL.createObjectURL(await tmaBlob(path));
      },
      first.current,
      (next) => {
        setState(next);
        setAt(player.current?.at ?? 0);
      },
      (error) => failed.current(error),
    ));
  return {
    state,
    at,
    player: {
      toggle: () => ready().toggle(),
      seek: (to: number) => {
        ready().seek(to);
        setAt(to);
      },
      choose: (version: Version) => ready().choose(version),
    },
  };
}
