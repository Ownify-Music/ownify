import { useEffect, useRef, useState } from 'react';
import { tmaBlob } from '../../api/client';
import { CutPlayer, type Playing } from './cutPlayer';
import { trackQuery } from './hooks';

/** Sound for the time the choice is open; the track is fetched at the first tap. */
export function useListening(trackId: string, onFail: (error: unknown) => void) {
  const [playing, setPlaying] = useState<Playing | null>(null);
  const player = useRef<CutPlayer | null>(null);
  const failed = useRef(onFail);
  failed.current = onFail;

  useEffect(
    () => () => {
      player.current?.dispose();
      player.current = null;
    },
    [trackId],
  );

  const ready = () =>
    (player.current ??= new CutPlayer(
      new Audio(),
      async () => URL.createObjectURL(await tmaBlob(`${trackQuery(trackId)}/listen`)),
      setPlaying,
      (error) => failed.current(error),
    ));
  return {
    playing,
    play: (name: string, start: number, end: number) =>
      void ready().play(name, start, end),
    stop: () => {
      if (playing) player.current?.stop();
    },
  };
}
