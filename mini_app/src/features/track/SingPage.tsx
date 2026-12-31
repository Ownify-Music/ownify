import { LoaderCircle, Pause, Play } from 'lucide-react';
import { memo, useEffect, useRef, useState, type RefObject } from 'react';
import { useParams } from 'react-router-dom';
import type { SungLine, TrackFacts } from '../../api/types';
import Icon from '../../components/Icon';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import { Skeleton } from '../../components/Skeleton';
import { SegmentedControl } from '../../components/Tabs';
import { useFormat } from '../../i18n/format';
import { useErrorText } from '../../i18n/useErrorText';
import { useT } from '../../i18n/useT';
import { useToast } from '../../providers/ToastProvider';
import { useSungLines, useTrack, useTrackLyrics } from './hooks';
import { lineAt, linesOnly, wordsBegun } from './singing';
import { type SingState, type Version } from './singPlayer';
import { useSinging } from './useSinging';

/** The text stays where a finger or a wheel put it for this long. */
const LEFT_ALONE_MS = 4000;
const SEEK_STEP_MS = 1000;

/** The lyrics of a track lighting up as they are sung. */
export default function SingPage() {
  const { trackId = '' } = useParams();
  const track = useTrack(trackId);
  const words = useSungLines(trackId);
  const lyrics = useTrackLyrics(trackId);
  const failed = [track, words, lyrics].find((query) => query.isError);
  if (failed) {
    return (
      <Page width="text">
        <QueryError query={failed} />
      </Page>
    );
  }
  if (!track.data || !words.data || !lyrics.data) {
    return (
      <Page width="text">
        <Skeleton className="h-8 w-3/5" />
        <Skeleton className="h-80" />
      </Page>
    );
  }
  const lines = words.data.lines.length > 0 ? words.data.lines : linesOnly(lyrics.data);
  return <Stage key={track.data.id} track={track.data} lines={lines} />;
}

function Stage({ track, lines }: { track: TrackFacts; lines: SungLine[] }) {
  const t = useT();
  const toast = useToast();
  const errorText = useErrorText();
  const instrumental = track.singalong?.instrumental ?? false;
  const { state, at, player } = useSinging(track.id, instrumental, (error) =>
    toast(errorText(error)),
  );
  const current = lineAt(lines, at);
  const list = useRef<HTMLOListElement>(null);
  useFollowing(list, current, state.playing);
  const seek = useRef(player.seek);
  seek.current = player.seek;
  const [onLine] = useState(() => (time: number) => seek.current(time));

  return (
    <Page width="text">
      <header className="flex flex-col gap-1">
        <h1 className="text-title text-balance break-words text-ink">
          <bdi>{track.title || t('unknown')}</bdi>
        </h1>
        {track.artist ? (
          <p className="text-body break-words text-muted">
            <bdi>{track.artist}</bdi>
          </p>
        ) : null}
      </header>
      {lines.length > 0 ? (
        <ol ref={list} className="flex flex-col gap-1 pb-4">
          {lines.map((line, index) => (
            <Line
              key={index}
              line={line}
              place={index < current ? 'sung' : index === current ? 'now' : 'later'}
              // only the line that is sung is drawn anew
              begun={index === current ? wordsBegun(line.words, at) : 0}
              onSeek={onLine}
            />
          ))}
        </ol>
      ) : (
        <p className="text-small text-muted">{t('sing-no-times')}</p>
      )}
      <Controls
        state={state}
        at={at}
        length={track.duration_ms ?? 0}
        instrumental={instrumental}
        player={player}
      />
    </Page>
  );
}

const COLORS = { sung: 'text-muted', now: 'text-ink', later: 'text-faint' };

const Line = memo(function Line({
  line,
  place,
  begun,
  onSeek,
}: {
  line: SungLine;
  place: 'sung' | 'now' | 'later';
  begun: number;
  onSeek: (at: number) => void;
}) {
  const now = place === 'now';
  return (
    <li aria-current={now || undefined}>
      <button
        type="button"
        onClick={() => onSeek(line.time_ms)}
        className="flex min-h-8 w-full flex-col rounded-small py-1.5 text-start"
      >
        <span
          dir="auto"
          // no transitions: words that fade in come late
          className={`text-title break-words ${COLORS[place]}`}
        >
          {line.words.length === 0
            ? line.text || '♪'
            : line.words.map((word, index) => (
                <span
                  key={index}
                  className={now && index < begun ? 'text-accent' : undefined}
                >
                  {word.text}
                </span>
              ))}
        </span>
        {line.second ? (
          <span
            dir="auto"
            className={`text-body break-words ${now ? 'text-muted' : 'text-faint'}`}
          >
            {line.second}
          </span>
        ) : null}
      </button>
    </li>
  );
});

interface Player {
  toggle: () => void;
  seek: (at: number) => void;
  choose: (version: Version) => void;
}

function Controls({
  state,
  at,
  length,
  instrumental,
  player,
}: {
  state: SingState;
  at: number;
  length: number;
  instrumental: boolean;
  player: Player;
}) {
  const t = useT();
  const format = useFormat();
  const sounding = state.playing || state.waiting;
  return (
    <div
      role="toolbar"
      aria-label={t('sing-title')}
      className="sticky bottom-3 z-10 flex flex-col gap-2.5 rounded-card border border-line bg-surface p-3 shadow-floating"
    >
      <div className="flex items-center gap-3">
        <button
          type="button"
          aria-label={t(sounding ? 'sing-pause' : 'sing-play')}
          onClick={player.toggle}
          className="flex size-11 shrink-0 items-center justify-center rounded-full bg-accent text-accent-ink"
        >
          {state.waiting ? (
            <Icon icon={LoaderCircle} className="animate-spin" />
          ) : (
            <Icon icon={sounding ? Pause : Play} />
          )}
        </button>
        <input
          type="range"
          dir="ltr"
          aria-label={t('sing-position')}
          aria-valuetext={format.duration(at)}
          min={0}
          max={Math.max(length, SEEK_STEP_MS)}
          step={SEEK_STEP_MS}
          value={Math.min(at, length)}
          onChange={(event) => player.seek(Number(event.target.value))}
          className="h-8 min-w-0 flex-1 accent-accent"
        />
        <span dir="ltr" className="shrink-0 text-caption text-muted tabular-nums">
          {format.duration(at)} / {format.duration(length)}
        </span>
      </div>
      {instrumental ? (
        <SegmentedControl<Version>
          label={t('sing-version')}
          options={[
            { value: 'instrumental', label: t('sing-without-voice') },
            { value: 'voice', label: t('sing-with-voice') },
          ]}
          value={state.version}
          onChange={player.choose}
        />
      ) : null}
    </div>
  );
}

/** Keeps the line that is sung in the middle, unless the text is being read. */
function useFollowing(
  list: RefObject<HTMLOListElement | null>,
  current: number,
  playing: boolean,
) {
  const touched = useRef(0);
  useEffect(() => {
    const touch = () => {
      touched.current = Date.now();
    };
    window.addEventListener('wheel', touch, { passive: true });
    window.addEventListener('touchmove', touch, { passive: true });
    return () => {
      window.removeEventListener('wheel', touch);
      window.removeEventListener('touchmove', touch);
    };
  }, []);
  useEffect(() => {
    if (!playing || Date.now() - touched.current < LEFT_ALONE_MS) return;
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    list.current?.children[current]?.scrollIntoView({
      block: 'center',
      behavior: still ? 'auto' : 'smooth',
    });
  }, [list, current, playing]);
}
