import { MicVocal } from 'lucide-react';
import { useMemo, useRef } from 'react';
import { artistPath } from '../../api/paths';
import type { TmaArtist } from '../../api/types';
import Cover from '../../components/Cover';
import EmptyLibrary from '../../components/EmptyLibrary';
import ListRow, { ListCard } from '../../components/ListRow';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import ScanButton from '../../components/ScanButton';
import { RowsSkeleton } from '../../components/Skeleton';
import { useArtists } from '../../hooks/useLibrary';
import { useT } from '../../i18n/useT';
import LibraryViews from './LibraryViews';

/** Digits and signs go together under "#". */
export function initialOf(name: string): string {
  const written = name.trim().normalize('NFC').charAt(0);
  // "É" goes with "E", but the Cyrillic "Й" is a letter of its own
  const first = (
    /\p{Script=Cyrillic}/u.test(written) ? written : written.normalize('NFKD').charAt(0)
  ).toUpperCase();
  return /\p{L}/u.test(first) ? first : '#';
}

/** Neighbours with the same first letter, in the order of the list. */
export function byInitial(artists: TmaArtist[]): [string, TmaArtist[]][] {
  const groups = new Map<string, TmaArtist[]>();
  for (const artist of artists) {
    const initial = initialOf(artist.name ?? '');
    groups.set(initial, [...(groups.get(initial) ?? []), artist]);
  }
  return [...groups];
}

export default function ArtistsPage() {
  const t = useT();
  const artists = useArtists();
  const groups = useMemo(() => byInitial(artists.data?.items ?? []), [artists.data]);
  const sections = useRef(new Map<string, HTMLElement>());

  return (
    <Page title={t('library-title')} actions={<ScanButton />}>
      <LibraryViews view="artists" />
      {artists.isPending ? (
        <RowsSkeleton rows={8} />
      ) : artists.isError ? (
        <QueryError query={artists} />
      ) : groups.length === 0 ? (
        <EmptyLibrary />
      ) : (
        <div className="flex items-start gap-4">
          <div className="flex min-w-0 flex-1 flex-col gap-4">
            {groups.map(([initial, list]) => (
              <section
                key={initial}
                aria-label={initial}
                ref={(element) => {
                  if (element) sections.current.set(initial, element);
                  else sections.current.delete(initial);
                }}
                className="flex scroll-mt-4 flex-col gap-1.5"
              >
                <h2 aria-hidden className="px-1 text-card-title text-muted">
                  {initial}
                </h2>
                <ListCard>
                  {list.map((artist) => (
                    <ListRow
                      key={artist.id}
                      to={artistPath(artist.id)}
                      thumb={
                        <Cover
                          slot="thumb"
                          id={artist.cover_art_id}
                          alt=""
                          icon={MicVocal}
                          round
                        />
                      }
                      title={artist.name || t('unknown')}
                      subtitle={t('album-count', { count: artist.album_count ?? 0 })}
                    />
                  ))}
                </ListCard>
              </section>
            ))}
          </div>
          {groups.length > 1 ? (
            <nav
              aria-label={t('artists-index')}
              className="sticky top-4 hidden max-h-[calc(100dvh-2rem)] w-8 shrink-0 flex-col overflow-y-auto @expanded:flex"
            >
              {groups.map(([initial]) => (
                <button
                  key={initial}
                  type="button"
                  onClick={() =>
                    sections.current.get(initial)?.scrollIntoView({ block: 'start' })
                  }
                  className="flex min-h-6 items-center justify-center rounded-small text-caption font-medium text-muted hover:bg-surface-2 hover:text-ink"
                >
                  {initial}
                </button>
              ))}
            </nav>
          ) : null}
        </div>
      )}
    </Page>
  );
}
