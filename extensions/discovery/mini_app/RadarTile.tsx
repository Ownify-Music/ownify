import { Radar } from 'lucide-react';
import { Icon, Tile, TileMore, useT } from '../../ui';

/** The way to the page from the home page. */
export default function RadarTile() {
  const t = useT();
  return (
    <Tile to="/radar">
      <h2 className="flex items-center justify-between gap-3 text-card-title text-ink">
        {t('discovery-title')}
        <Icon icon={Radar} className="text-muted" />
      </h2>
      <p className="text-small text-muted">{t('discovery-tile-hint')}</p>
      <TileMore>{t('discovery-tile-more')}</TileMore>
    </Tile>
  );
}
