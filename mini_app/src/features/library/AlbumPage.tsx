import { useState, type CSSProperties } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { commonFormat } from '../../api/fileFormat';
import { trackPath } from '../../api/paths';
import type { DeletionTargets } from '../../api/types';
import DeletionDialog from '../../components/DeletionDialog';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import { RowsSkeleton, Skeleton } from '../../components/Skeleton';
import TrackRow, { TrackList } from '../../components/TrackRow';
import { wasDeleted } from '../../hooks/useDeletion';
import { useAlbum } from '../../hooks/useLibrary';
import { useSelection } from '../../hooks/useSelection';
import AlbumHeader from './AlbumHeader';
import AlbumSide from './AlbumSide';
import { useCoverTint } from './coverTint';
import SongsBar from './SongsBar';

export default function AlbumPage() {
  const { id = '' } = useParams();
  const album = useAlbum(id);
  const tint = useCoverTint(album.data?.cover_art_id);
  const navigate = useNavigate();
  const songs = (album.data?.songs ?? []).filter((song) => !wasDeleted(song.id));
  const selection = useSelection(songs.map((song) => song.id));
  const [deleting, setDeleting] = useState<DeletionTargets | null>(null);
  const deleted = () => {
    // nothing of it is left: its page goes as well
    if (deleting?.albums.length || deleting?.songs.length === songs.length) {
      navigate('/library', { replace: true });
    }
    selection.clear();
  };

  if (album.isError) {
    return (
      <Page>
        <QueryError query={album} />
      </Page>
    );
  }
  if (album.isPending) {
    return (
      <Page>
        <div className="flex flex-col items-center gap-4 @medium:flex-row @medium:items-end">
          <Skeleton className="size-60 @medium:size-55" />
          <div className="flex w-full flex-1 flex-col items-center gap-2 @medium:items-start">
            <Skeleton className="h-8 w-3/5" />
            <Skeleton className="h-5 w-2/5" />
          </div>
        </div>
        <RowsSkeleton rows={6} />
      </Page>
    );
  }

  const data = { ...album.data, songs };
  const usualFormat = commonFormat(data.songs.map((song) => song.format));
  return (
    <div className="relative isolate">
      <div
        aria-hidden
        className="tinted absolute inset-x-0 top-0 -z-10 h-100"
        style={tint ? ({ '--tint': tint } as CSSProperties) : undefined}
      />
      <Page>
        <AlbumHeader
          album={data}
          usualFormat={usualFormat}
          onSelect={selection.start}
          onDelete={() => setDeleting({ albums: [data.id], songs: [] })}
        />
        <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-4 @split:grid-cols-[minmax(0,1fr)_280px]">
          <TrackList tracks={data.songs} discOf={(song) => song.disc_number}>
            {(song) => (
              <TrackRow
                key={song.id}
                number={song.track_number}
                title={song.title}
                durationMs={song.duration_ms}
                format={song.format === usualFormat ? null : song.format}
                lyrics={
                  song.lyrics_status
                    ? {
                        status: song.lyrics_status,
                        synced: song.synced,
                        language: song.source_language,
                      }
                    : null
                }
                to={trackPath(id, song.id)}
                selection={selection.item(song.id)}
              />
            )}
          </TrackList>
          <AlbumSide album={data} />
        </div>
        {selection.active ? (
          <SongsBar
            album={data}
            chosen={songs.filter((song) => selection.ids.includes(song.id))}
            onDone={selection.clear}
            onDelete={() => setDeleting({ albums: [], songs: selection.ids })}
          />
        ) : null}
        <DeletionDialog
          targets={deleting}
          onClose={() => setDeleting(null)}
          onDeleted={deleted}
        />
      </Page>
    </div>
  );
}
