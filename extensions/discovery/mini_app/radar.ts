import { useQuery } from '@tanstack/react-query';
import { useCallback, useEffect, useRef, useState } from 'react';
import { tmaGet, tmaPost } from '../../api/client';
import type { ExtensionJob, TmaAlbumList } from '../../api/types';
import { useT, useToast } from '../../ui';
import { PreviewPlayer, type Playing } from './player';

export const RADAR = 'discovery';

/** A track the module suggests, as a catalog has it. */
export interface Suggestion {
  artist: string;
  title: string;
  album: string | null;
  year: number | null;
  cover: string | null;
  reason: string;
  source: string;
  source_id: string;
  link: string | null;
}

/** The result of a selection. */
export interface Selection {
  /** What it started from; empty for what was played lately. */
  about: string;
  picks: Suggestion[];
}

export const pickId = (pick: Suggestion) => `${pick.source}:${pick.source_id}`;

/** What was played last, to choose from before anything is typed. */
export function useRecentAlbums(enabled: boolean) {
  return useQuery({
    queryKey: ['radar-recent-albums'],
    queryFn: () => tmaGet<TmaAlbumList>('/albums?type=recent&size=20'),
    enabled,
    staleTime: 60_000,
  });
}

async function askAddress(id: string): Promise<string | null> {
  const [source, trackId] = id.split(':');
  const job = await tmaPost<ExtensionJob<{ url: string }>>(
    `/remote-extensions/${RADAR}/actions/preview`,
    { target: null, params: { source, id: trackId } },
  );
  if (job.state === 'failed') throw new Error(job.message ?? '');
  return job.data?.url ?? null;
}

/** The previews of the page: one sounds at a time, none after the page. */
export function usePreviews() {
  const t = useT();
  const toast = useToast();
  const [playing, setPlaying] = useState<Playing | null>(null);
  const player = useRef<PreviewPlayer | null>(null);
  const say = useRef<(failure: 'missing' | 'blocked') => void>(() => undefined);
  say.current = (failure) =>
    toast(t(failure === 'missing' ? 'discovery-no-preview' : 'discovery-preview-failed'));

  useEffect(() => {
    const made = new PreviewPlayer(new Audio(), askAddress, setPlaying, (failure) =>
      say.current(failure),
    );
    player.current = made;
    return () => {
      made.dispose();
      player.current = null;
    };
  }, []);

  const toggle = useCallback((id: string) => void player.current?.toggle(id), []);
  return { playing, toggle };
}
