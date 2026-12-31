import { ExternalLink, Play, Square } from 'lucide-react';
import { Link } from 'react-router-dom';
import { albumPath } from '../../api/paths';
import {
  Button,
  Card,
  Chip,
  Cover,
  IconButton,
  openExternal,
  ProgressBar,
  Slot,
  useT,
} from '../../ui';
import type { Playing } from './player';
import { pickId, type Suggestion } from './radar';

/** A suggested track: what it is, why, how it sounds, how to get it. */
export default function PickCard({
  pick,
  albumId,
  playing,
  onListen,
}: {
  pick: Suggestion;
  /** The album of the library that has it by now. */
  albumId: string | null | undefined;
  playing: Playing | null;
  onListen: (id: string) => void;
}) {
  const t = useT();
  const id = pickId(pick);
  const mine = playing?.id === id ? playing : null;
  return (
    <Card flat className="flex min-w-0 flex-col gap-2.5">
      <div className="flex min-w-0 gap-3">
        <div className="w-18 shrink-0">
          <Cover slot="rail" src={pick.cover} alt="" />
        </div>
        <div className="flex min-w-0 flex-1 flex-col gap-0.5">
          <h2 className="line-clamp-2 text-card-title break-words text-ink" data-truncate>
            <bdi>{pick.title}</bdi>
          </h2>
          <p className="line-clamp-2 text-small text-ink" data-truncate>
            <bdi>{pick.artist}</bdi>
          </p>
          <p className="truncate text-caption text-muted" data-truncate>
            <bdi>{pick.album}</bdi>
            {pick.album && pick.year ? ' · ' : null}
            {pick.year ? <bdi>{pick.year}</bdi> : null}
          </p>
        </div>
        {pick.link ? (
          <IconButton
            icon={ExternalLink}
            label={t('discovery-open-page')}
            onClick={() => openExternal(pick.link ?? '')}
            className="-me-2 -mt-2"
          />
        ) : null}
      </div>
      <p dir="auto" className="text-small break-words text-muted">
        {pick.reason}
      </p>
      <div className="mt-auto flex flex-wrap items-center gap-2">
        <Button
          size="sm"
          icon={mine?.phase === 'playing' ? Square : Play}
          onClick={() => onListen(id)}
        >
          {t(mine ? 'discovery-stop-button' : 'discovery-preview-button')}
        </Button>
        {albumId ? (
          <Link
            to={albumPath(albumId)}
            className="inline-flex min-h-8 items-center"
          >
            <Chip tone="ok">{t('discovery-in-library')}</Chip>
          </Link>
        ) : (
          <Slot
            name="suggestion.actions"
            track={{ artist: pick.artist, title: pick.title, link: pick.link }}
          />
        )}
      </div>
      {mine ? <ProgressBar percent={mine.progress} label={pick.title} /> : null}
    </Card>
  );
}
