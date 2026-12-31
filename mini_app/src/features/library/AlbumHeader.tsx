import { BookA, ListChecks, Share2, Trash2 } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { artistPath, glossaryPath } from '../../api/paths';
import type { TmaAlbumDetail } from '../../api/types';
import Cover from '../../components/Cover';
import FileChips from '../../components/FileChips';
import IconButton from '../../components/IconButton';
import LyricsActions from '../../components/LyricsActions';
import MoreActions, { SheetAction } from '../../components/MoreActions';
import RemoteActions from '../../components/RemoteActions';
import ShareSheet from '../../components/ShareSheet';
import Slot from '../../components/Slot';
import { useShareLink } from '../../hooks/shareLink';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';
import { isUntranslated } from './hooks';

/** The cover, the names and the facts of an album, and what can be done with it. */
export default function AlbumHeader({
  album,
  usualFormat,
  onSelect,
  onDelete,
}: {
  album: TmaAlbumDetail;
  usualFormat: string | null;
  onSelect: () => void;
  onDelete: () => void;
}) {
  const t = useT();
  const navigate = useNavigate();
  const link = useShareLink(`al_${album.id}`);
  const [sharing, setSharing] = useState(false);
  const more = (close: () => void) => (
    <>
      {link ? (
        <SheetAction
          title={t('share-button')}
          icon={Share2}
          onClick={() => {
            close();
            setSharing(true);
          }}
        />
      ) : null}
      {album.artist ? (
        <SheetAction
          title={t('glossary-title')}
          hint={t('glossary-about')}
          icon={BookA}
          onClick={() => navigate(glossaryPath(album.artist))}
        />
      ) : null}
      <Slot name="album.actions" album={album} close={close} />
      <SheetAction
        title={t('delete-album-button')}
        icon={Trash2}
        onClick={() => {
          close();
          onDelete();
        }}
      />
    </>
  );
  const format = useFormat();
  const facts = [
    album.year,
    album.genre,
    t('track-count', { count: album.songs.length }),
    format.playingTime(album.duration_ms),
    album.size_bytes ? format.size(album.size_bytes) : null,
  ].filter(Boolean);
  return (
    <header className="flex flex-col items-center gap-4 text-center @medium:flex-row @medium:items-end @medium:gap-6 @medium:text-start">
      <div className="w-60 shrink-0 rounded-control shadow-cover @medium:w-55 @expanded:w-65">
        <Cover slot="header" id={album.cover_art_id} alt="" />
      </div>
      <div className="flex min-w-0 max-w-full flex-1 flex-col items-center gap-2 @medium:items-start">
        <p className="text-caption font-semibold text-muted">{t('album-label')}</p>
        <h1 className="max-w-full text-title text-balance break-words text-ink">
          <bdi>{album.name}</bdi>
        </h1>
        {album.artist_id ? (
          <Link
            to={artistPath(album.artist_id)}
            className="inline-flex min-h-8 items-center text-body font-medium text-accent"
          >
            <bdi>{album.artist}</bdi>
          </Link>
        ) : (
          <p className="text-body text-ink">{album.artist}</p>
        )}
        <p className="text-small text-muted">
          {facts.map((fact, index) => (
            <span key={index}>
              {index > 0 ? ' · ' : null}
              <bdi>{fact}</bdi>
            </span>
          ))}
        </p>
        <FileChips
          format={album.format ?? usualFormat}
          lossy={album.quality === 'lossy'}
          gapless={album.gapless}
          centered
        >
          <Slot name="album.badges" album={album} />
        </FileChips>
        <div className="flex max-w-full flex-wrap items-start justify-center gap-2 pt-1 empty:hidden @medium:justify-start">
          {album.request_id ? (
            <LyricsActions
              requestId={album.request_id}
              untranslated={album.songs.filter(isUntranslated).length}
              tracks={album.songs.length}
              more={more}
            />
          ) : (
            <MoreActions>{more}</MoreActions>
          )}
          <IconButton icon={ListChecks} label={t('select-button')} onClick={onSelect} />
          <RemoteActions target={{ kind: 'album', id: album.id }} />
        </div>
        {link ? (
          <ShareSheet
            link={link}
            title={[album.artist, album.name].filter(Boolean).join(' — ')}
            open={sharing}
            onClose={() => setSharing(false)}
          />
        ) : null}
      </div>
    </header>
  );
}
