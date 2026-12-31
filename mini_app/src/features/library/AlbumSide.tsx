import { requestPath } from '../../api/paths';
import type { TmaAlbumDetail, TmaSong } from '../../api/types';
import Card, { MoreLink } from '../../components/Card';
import { useT } from '../../i18n/useT';
import { isUntranslated } from './hooks';

/** What the lyrics lack, and where the album came from. */
export default function AlbumSide({ album }: { album: TmaAlbumDetail }) {
  const t = useT();
  if (!album.request_id) return null;
  const count = (wanted: (song: TmaSong) => boolean) => album.songs.filter(wanted).length;
  const untranslated = count(isUntranslated);
  const missing = count((song) =>
    ['not_found', 'failed'].includes(song.lyrics_status ?? ''),
  );
  const lines = [
    untranslated > 0 && t('album-lyrics-untranslated', { count: untranslated }),
    missing > 0 && t('album-lyrics-missing', { count: missing }),
  ].filter(Boolean);
  return (
    <aside className="flex flex-col gap-3">
      <Card className="flex flex-col gap-1.5">
        <h2 className="text-card-title text-ink">{t('album-lyrics-title')}</h2>
        {lines.length > 0 ? (
          lines.map((line) => (
            <p key={String(line)} className="text-small text-muted">
              {line}
            </p>
          ))
        ) : (
          <p className="text-small text-muted">{t('album-lyrics-complete')}</p>
        )}
      </Card>
      <Card className="flex flex-col gap-1">
        <h2 className="text-card-title text-ink">
          {t(album.registered_by_scan ? 'album-from-scan' : 'album-from-request')}
        </h2>
        <MoreLink to={requestPath(album.request_id)}>
          {t('album-open-request')}
        </MoreLink>
      </Card>
    </aside>
  );
}
