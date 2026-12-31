import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { requestPath, trackPath } from '../../api/paths';
import type { SimilarTrack } from '../../api/types';
import Chip from '../../components/Chip';
import Cover from '../../components/Cover';
import Slot from '../../components/Slot';
import { useT } from '../../i18n/useT';

const LOOK = 'flex w-full min-w-0 flex-col gap-2 rounded-control';

/** A similar track: to its page, to its request, or what a module offers. */
export default function SuggestionCard({ track }: { track: SimilarTrack }) {
  const t = useT();
  const names = (
    <>
      <Cover slot="rail" src={track.cover_url} alt="" />
      <span className="flex min-w-0 flex-col gap-0.5">
        <bdi
          data-truncate
          className="line-clamp-2 text-small font-[560] break-words text-ink"
        >
          {track.title}
        </bdi>
        <bdi data-truncate className="truncate text-caption text-muted">
          {track.artist}
        </bdi>
      </span>
    </>
  );
  const linked = (to: string, chip: ReactNode) => (
    <Link to={to} className={LOOK}>
      {names}
      <span className="mt-auto flex">{chip}</span>
    </Link>
  );
  if (track.song_id && track.album_id) {
    return linked(
      trackPath(track.album_id, track.song_id),
      <Chip tone="ok">{t('track-in-library')}</Chip>,
    );
  }
  if (track.request_id) {
    return linked(
      requestPath(track.request_id),
      <Chip tone="info">{t('track-in-queue')}</Chip>,
    );
  }
  return (
    <div className={LOOK}>
      {names}
      <div className="mt-auto flex max-w-full empty:hidden">
        <Slot
          name="suggestion.actions"
          track={{ artist: track.artist, title: track.title, link: null }}
        />
      </div>
    </div>
  );
}
