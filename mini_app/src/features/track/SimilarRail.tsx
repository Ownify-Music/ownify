import { Rail, RailItem } from '../../components/Rail';
import { Skeleton } from '../../components/Skeleton';
import { useT } from '../../i18n/useT';
import { useSimilarTracks } from './hooks';
import SuggestionCard from './SuggestionCard';

const PLACEHOLDERS = [0, 1, 2, 3, 4, 5];

/** Tracks people hear together with this one; nothing known, nothing shown. */
export default function SimilarRail({ trackId }: { trackId: string }) {
  const t = useT();
  const { tracks, waiting } = useSimilarTracks(trackId);
  if (tracks.length === 0 && !waiting) return null;
  return (
    <section className="flex min-w-0 flex-col gap-3">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3">
        <h2 className="text-section text-ink">{t('track-similar-title')}</h2>
        <p className="text-caption text-muted">{t('track-similar-source')}</p>
      </div>
      <Rail>
        {tracks.length > 0
          ? tracks.map((track) => (
              <RailItem key={`${track.artist} ${track.title}`}>
                <SuggestionCard track={track} />
              </RailItem>
            ))
          : PLACEHOLDERS.map((index) => (
              <RailItem key={index}>
                <div className="flex w-full flex-col gap-2">
                  <Skeleton className="aspect-square w-full" />
                  <Skeleton className="h-4 w-4/5" />
                </div>
              </RailItem>
            ))}
      </Rail>
    </section>
  );
}
