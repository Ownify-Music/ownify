import { useQueryClient } from '@tanstack/react-query';
import { Trash2 } from 'lucide-react';
import { useState } from 'react';
import { Link, Navigate, useNavigate, useParams } from 'react-router-dom';
import { albumPath, artistPath, trackPath } from '../../api/paths';
import type { DeletionTargets, TmaAlbumDetail, TrackFacts } from '../../api/types';
import Cover from '../../components/Cover';
import DeletionDialog from '../../components/DeletionDialog';
import FileChips from '../../components/FileChips';
import MoreActions, { SheetAction } from '../../components/MoreActions';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import RemoteActions from '../../components/RemoteActions';
import { Skeleton } from '../../components/Skeleton';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';
import { useTrack } from './hooks';
import LyricsCard from './LyricsCard';
import SimilarRail from './SimilarRail';
import SingCard from './SingCard';
import SoundCard from './SoundCard';
import TrimCard from './TrimCard';

const LINK = 'inline-flex min-h-8 max-w-full items-center font-medium text-accent';

function TrackHeader({
  track,
  onDelete,
}: {
  track: TrackFacts;
  onDelete: () => void;
}) {
  const t = useT();
  const format = useFormat();
  const number = track.track_number;
  const disc = track.disc_number;
  const position =
    number === null
      ? null
      : disc && disc > 1
        ? t('track-position-disc', { number: String(number), disc: String(disc) })
        : t('track-position', { number: String(number) });
  const facts = [
    position,
    track.duration_ms ? format.duration(track.duration_ms) : null,
  ].filter(Boolean);
  return (
    <header className="flex items-start gap-4 @medium:items-end @medium:gap-6">
      <div className="w-24 shrink-0 rounded-control shadow-cover @medium:w-40">
        <Cover slot="rail" id={track.cover_art_id} alt="" />
      </div>
      <div className="flex min-w-0 flex-1 flex-col items-start gap-1.5">
        <h1 className="max-w-full text-title text-balance break-words text-ink">
          <bdi>{track.title || t('unknown')}</bdi>
        </h1>
        <div className="flex max-w-full flex-col items-start text-body">
          {track.artist && track.artist_id ? (
            <Link to={artistPath(track.artist_id)} className={LINK}>
              <bdi className="min-w-0 break-words">{track.artist}</bdi>
            </Link>
          ) : null}
          {track.album && track.album_id ? (
            <Link to={albumPath(track.album_id)} className={LINK}>
              <bdi className="min-w-0 break-words">{track.album}</bdi>
            </Link>
          ) : null}
        </div>
        <p className="text-small text-muted">{facts.join(' · ')}</p>
        <FileChips format={track.format} lossy={track.lossy} gapless={null} />
        <div className="flex max-w-full flex-wrap items-start gap-2 pt-1">
          <RemoteActions target={{ kind: 'track', id: track.id }} size="sm" />
          <MoreActions>
            {(close) => (
              <SheetAction
                title={t('delete-track-button')}
                icon={Trash2}
                onClick={() => {
                  close();
                  onDelete();
                }}
              />
            )}
          </MoreActions>
        </div>
      </div>
    </header>
  );
}

/** Everything the library knows about one track. */
export default function TrackPage() {
  const { albumId = '', trackId = '' } = useParams();
  const track = useTrack(trackId);
  const navigate = useNavigate();
  const client = useQueryClient();
  const [deleting, setDeleting] = useState<DeletionTargets | null>(null);
  const leave = () => {
    // the album's own page, unless this was all of it
    const album = client.getQueryData<TmaAlbumDetail>(['album', albumId]);
    const left = album?.songs.some((song) => song.id !== trackId) ?? true;
    navigate(left ? albumPath(albumId) : '/library', { replace: true });
  };

  if (track.isError) {
    return (
      <Page>
        <QueryError query={track} />
      </Page>
    );
  }
  if (track.isPending) {
    return (
      <Page>
        <div className="flex items-end gap-4">
          <Skeleton className="size-24 @medium:size-40" />
          <div className="flex flex-1 flex-col gap-2">
            <Skeleton className="h-8 w-3/5" />
            <Skeleton className="h-5 w-2/5" />
          </div>
        </div>
        <Skeleton className="h-60" />
      </Page>
    );
  }
  const { data } = track;
  // an address with another album: "back" must lead to the right one
  if (data.album_id && data.album_id !== albumId) {
    return <Navigate to={trackPath(data.album_id, data.id)} replace />;
  }
  return (
    <Page>
      <TrackHeader
        track={data}
        onDelete={() => setDeleting({ albums: [], songs: [data.id] })}
      />
      <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-4 @split:grid-cols-2 @split:grid-rows-[auto_auto_1fr]">
        <SoundCard sound={data.sound} />
        <div className="min-w-0 @split:row-span-3">
          <LyricsCard track={data} />
        </div>
        {data.trim ? <TrimCard key={data.id} track={data} offer={data.trim} /> : null}
        {data.singalong ? <SingCard track={data} offer={data.singalong} /> : null}
      </div>
      <SimilarRail key={data.id} trackId={data.id} />
      <DeletionDialog
        targets={deleting}
        onClose={() => setDeleting(null)}
        onDeleted={leave}
      />
    </Page>
  );
}
