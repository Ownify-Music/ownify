import type { TrackFacts } from '../../api/types';
import Card from '../../components/Card';
import Chip from '../../components/Chip';
import QueryError from '../../components/QueryError';
import { canRetryLyrics, lyricsCaption, lyricsTone } from '../../components/lyricsState';
import RetryLyricsButton from '../../components/RetryLyricsButton';
import { Skeleton } from '../../components/Skeleton';
import { useT } from '../../i18n/useT';
import { useTrackLyrics } from './hooks';
import LyricsView from './LyricsView';

/** The whole lyrics of the track with what is known about them. */
export default function LyricsCard({ track }: { track: TrackFacts }) {
  const t = useT();
  const lyrics = useTrackLyrics(track.id);
  if (lyrics.isPending) return <Skeleton className="h-60" />;
  if (lyrics.isError) {
    return (
      <Card>
        <QueryError query={lyrics} />
      </Card>
    );
  }
  const { status, kind, source_language: language, lines, edited } = lyrics.data;
  // the server finds a track of a request by its number alone, and numbers
  // begin again on every disc
  const number = (track.disc_number ?? 1) === 1 ? track.track_number : null;
  return (
    <Card className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-section text-ink">{t('album-lyrics-title')}</h2>
        {status ? (
          <span className="flex flex-wrap gap-1.5">
            <Chip tone={lyricsTone(status)}>
              {lyricsCaption(t, { status, synced: kind === 'synced', language })}
            </Chip>
            {edited ? <Chip>{t('lyrics-edited-chip')}</Chip> : null}
          </span>
        ) : null}
      </div>
      {lines.length > 0 ? (
        <LyricsView
          key={track.id}
          songId={track.id}
          artist={track.artist}
          lyrics={lyrics.data}
        />
      ) : status === null ? (
        <p className="text-small text-muted">{t('problem-lyrics_not_found')}</p>
      ) : null}
      {status && status !== 'pending' && (canRetryLyrics(status) || edited) &&
      track.request_id &&
      number !== null ? (
        <RetryLyricsButton requestId={track.request_id} number={number} />
      ) : null}
    </Card>
  );
}
