import { ChevronDown, ChevronRight } from 'lucide-react';
import { useId, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { useFormat } from '../i18n/format';
import { useT } from '../i18n/useT';
import type { ItemSelection } from '../hooks/useSelection';
import Checkbox from './Checkbox';
import Icon, { DirectionalIcon } from './Icon';
import RowsCard from './RowsCard';
import { lyricsCaption, lyricsTone, type TrackLyrics } from './lyricsState';
import { TONE_FILL } from './tone';

interface TrackRowProps {
  number: number | null;
  title: string;
  lyrics?: TrackLyrics | null;
  /** Shown after the title: a format that differs from the album's. */
  format?: string | null;
  durationMs?: number | null;
  /** The track came along with the ones asked for. */
  notRequested?: boolean;
  /** More about the track: with it the row opens. */
  details?: ReactNode;
  /** The page of the track; instead of `details`. */
  to?: string;
  /** In a list whose tracks can be chosen; with `to`. */
  selection?: ItemSelection;
}

/** A track of an album: number, title, state of its lyrics, playing time. */
export default function TrackRow({
  number,
  title,
  lyrics,
  format,
  durationMs,
  notRequested = false,
  details,
  to,
  selection,
}: TrackRowProps) {
  const t = useT();
  const formats = useFormat();
  const detailsId = useId();
  const [open, setOpen] = useState(false);
  const row = (
    <>
      <span className="flex w-7 shrink-0 justify-end text-small text-faint tabular-nums">
        {selection?.active ? <Checkbox checked={selection.selected} /> : (number ?? '·')}
      </span>
      <span className="flex min-w-0 flex-1 flex-col gap-x-4 gap-y-0.5 @medium:flex-row @medium:items-center">
        <span className="flex min-w-0 flex-1 items-baseline gap-2">
          <bdi data-truncate className="truncate text-body text-ink">
            {title}
          </bdi>
          {format ? (
            <span className="shrink-0 text-caption text-faint">{format}</span>
          ) : null}
        </span>
        {lyrics || notRequested ? (
          <span className="flex min-w-0 items-center gap-1.5 text-caption text-muted">
            {lyrics ? (
              <span
                aria-hidden
                className={`size-1.75 shrink-0 rounded-full ${TONE_FILL[lyricsTone(lyrics.status)]}`}
              />
            ) : null}
            <span data-truncate className="truncate">
              {[lyrics && lyricsCaption(t, lyrics), notRequested && t('track-not-requested')]
                .filter(Boolean)
                .join(' · ')}
            </span>
          </span>
        ) : null}
      </span>
      {durationMs ? (
        <span className="shrink-0 text-small text-muted tabular-nums">
          {formats.duration(durationMs)}
        </span>
      ) : null}
    </>
  );
  const look = 'flex min-h-11 w-full items-center gap-3 px-3 py-2 text-start';
  return (
    <li className={notRequested && !open ? 'opacity-70' : ''}>
      {details ? (
        <>
          <button
            type="button"
            aria-expanded={open}
            aria-controls={detailsId}
            onClick={() => setOpen((value) => !value)}
            className={`${look} rounded-control hover:bg-surface-2`}
          >
            {row}
            <Icon
              icon={ChevronDown}
              size={16}
              className={`text-faint transition-transform duration-150 ${open ? 'rotate-180' : ''}`}
            />
          </button>
          <div id={detailsId} hidden={!open} className="ps-13 pe-3 pt-1 pb-3">
            {open ? details : null}
          </div>
        </>
      ) : to ? (
        <Link
          to={to}
          {...selection?.props}
          className={`${look} rounded-control ${
            selection?.selected ? 'bg-accent-soft' : 'hover:bg-surface-2'
          } ${selection ? 'touch-callout-none' : ''}`}
        >
          {row}
          {selection?.active ? null : (
            <DirectionalIcon icon={ChevronRight} size={16} className="text-faint" />
          )}
        </Link>
      ) : (
        <div className={look}>{row}</div>
      )}
    </li>
  );
}

/** Tracks by disc; one disc needs no heading. */
export function TrackList<T>({
  tracks,
  discOf,
  children,
}: {
  tracks: T[];
  discOf: (track: T) => number | null;
  children: (track: T) => ReactNode;
}) {
  const t = useT();
  const discs = new Map<number, T[]>();
  for (const track of tracks) {
    const disc = discOf(track) ?? 1;
    discs.set(disc, [...(discs.get(disc) ?? []), track]);
  }
  const ordered = [...discs].sort(([a], [b]) => a - b);
  return (
    <div className="flex flex-col gap-4">
      {ordered.map(([disc, list]) => (
        <section key={disc} className="flex flex-col gap-2">
          {ordered.length > 1 ? (
            <h3 className="text-card-title text-muted">{t('album-disc', { number: String(disc) })}</h3>
          ) : null}
          <RowsCard as="ol">
            {list.map(children)}
          </RowsCard>
        </section>
      ))}
    </div>
  );
}
