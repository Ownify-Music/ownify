import { MicVocal } from 'lucide-react';
import { useParams } from 'react-router-dom';
import AlbumCard, { AlbumGrid } from '../../components/AlbumCard';
import { Section } from '../../components/Card';
import Cover from '../../components/Cover';
import EmptyState from '../../components/EmptyState';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import { GridSkeleton, Skeleton } from '../../components/Skeleton';
import Slot from '../../components/Slot';
import { useT } from '../../i18n/useT';
import ArtistAbout from './ArtistAbout';
import { useArtist } from './hooks';

export default function ArtistPage() {
  const t = useT();
  const { id = '' } = useParams();
  const artist = useArtist(id);

  if (artist.isError) {
    return (
      <Page>
        <QueryError query={artist} />
      </Page>
    );
  }
  if (artist.isPending) {
    return (
      <Page>
        <div className="flex items-center gap-4">
          <Skeleton className="size-24 rounded-full" />
          <Skeleton className="h-8 w-48" />
        </div>
        <GridSkeleton />
      </Page>
    );
  }

  const { name, album_count: count, cover_art_id: cover, albums } = artist.data;
  const ref = { id, name };
  return (
    <Page>
      <header className="flex items-center gap-4 @medium:gap-5">
        <div className="w-24 shrink-0 @medium:w-33">
          <Cover
            slot="rail"
            id={cover ?? albums[0]?.cover_art_id}
            alt=""
            icon={MicVocal}
            round
          />
        </div>
        <div className="flex min-w-0 flex-col gap-1">
          <h1 className="text-title text-balance break-words text-ink">
            <bdi>{name || t('unknown')}</bdi>
          </h1>
          <p className="text-small text-muted">{t('artist-albums', { count: count ?? 0 })}</p>
          <div className="mt-1 flex flex-wrap gap-2 empty:hidden">
            <Slot name="artist.actions" artist={ref} />
          </div>
        </div>
      </header>
      {albums.length > 0 ? (
        <Section title={t('artist-in-library')}>
          <AlbumGrid>
            {albums.map((album) => (
              <AlbumCard key={album.id} album={album} showArtist={false} />
            ))}
          </AlbumGrid>
        </Section>
      ) : (
        <EmptyState title={t('artist-empty')} />
      )}
      <Slot name="artist.detail" artist={ref} />
      <ArtistAbout id={id} />
    </Page>
  );
}
