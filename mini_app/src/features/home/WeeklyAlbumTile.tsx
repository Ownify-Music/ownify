import { useQuery } from '@tanstack/react-query';
import { tmaGet } from '../../api/client';
import { albumPath } from '../../api/paths';
import type { WeeklyAlbum } from '../../api/types';
import { Tile, TileMore } from '../../components/Card';
import Cover from '../../components/Cover';
import { useT } from '../../i18n/useT';

/** The album of the week; no tile without one. */
export default function WeeklyAlbumTile() {
  const t = useT();
  const album = useQuery({
    queryKey: ['weekly-album'],
    queryFn: () => tmaGet<WeeklyAlbum>('/weekly-album'),
    staleTime: 600_000,
    retry: false,
  }).data?.album;
  if (!album) return null;
  return (
    <Tile to={albumPath(album.id)}>
      <h2 className="text-card-title text-ink">{t('weekly-title')}</h2>
      <span className="flex items-center gap-3.5">
        <span className="w-24 shrink-0">
          <Cover slot="rail" id={album.cover_art_id} alt="" />
        </span>
        <span className="flex min-w-0 flex-col gap-0.5">
          <bdi
            data-truncate
            className="line-clamp-2 text-body font-[560] break-words text-ink"
          >
            {album.name}
          </bdi>
          <span data-truncate className="truncate text-small text-muted">
            {album.artist ? <bdi>{album.artist}</bdi> : null}
            {album.artist && album.year ? ' · ' : null}
            {album.year}
          </span>
        </span>
      </span>
      <TileMore>{t('home-weekly-open')}</TileMore>
    </Tile>
  );
}
