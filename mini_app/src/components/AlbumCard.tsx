import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { albumPath } from '../api/paths';
import type { TmaAlbumSummary } from '../api/types';
import type { ItemSelection } from '../hooks/useSelection';
import Checkbox from './Checkbox';
import Cover, { type CoverSlot, type CoverTag } from './Cover';
import { Rail, RailItem } from './Rail';

const TAGS: Partial<Record<string, CoverTag>> = { hires: 'hi-res', lossy: 'lossy' };

interface AlbumCardProps {
  album: TmaAlbumSummary;
  slot?: Extract<CoverSlot, 'grid' | 'rail'>;
  /** Off on the artist's own page. */
  showArtist?: boolean;
  /** In a list whose albums can be chosen. */
  selection?: ItemSelection;
}

/** An album of the library: the whole card opens it. */
export default function AlbumCard({
  album,
  slot = 'grid',
  showArtist = true,
  selection,
}: AlbumCardProps) {
  const tag = TAGS[album.quality ?? ''];
  const artist = showArtist ? album.artist : null;
  return (
    <Link
      to={albumPath(album.id)}
      {...selection?.props}
      className={`group flex w-full min-w-0 flex-col gap-2 rounded-control ${
        selection ? 'touch-callout-none' : ''
      }`}
    >
      <span className="relative block">
        <Cover
          slot={slot}
          id={album.cover_art_id}
          alt=""
          tags={tag ? [tag] : []}
          className={`transition-opacity duration-150 group-hover:opacity-90 ${
            selection?.selected ? 'outline-3 outline-accent' : ''
          }`}
        />
        {selection?.active ? (
          <span className="absolute end-1.5 top-1.5">
            <Checkbox round checked={selection.selected} />
          </span>
        ) : null}
      </span>
      <span className="flex min-w-0 flex-col gap-0.5">
        <bdi
          data-truncate
          className="line-clamp-2 text-small font-[560] break-words text-ink"
        >
          {album.name}
        </bdi>
        <span data-truncate className="truncate text-caption text-muted">
          {artist ? <bdi>{artist}</bdi> : null}
          {artist && album.year ? ' · ' : null}
          {album.year}
        </span>
      </span>
    </Link>
  );
}

/** Album cards in as many columns as fit. */
export function AlbumGrid({ children }: { children: ReactNode }) {
  return <div className="album-grid">{children}</div>;
}

/** Album cards in one row that scrolls sideways. */
export function AlbumRail({ albums }: { albums: TmaAlbumSummary[] }) {
  return (
    <Rail>
      {albums.map((album) => (
        <RailItem key={album.id}>
          <AlbumCard album={album} slot="rail" />
        </RailItem>
      ))}
    </Rail>
  );
}
