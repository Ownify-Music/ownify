import { ListChecks, Trash2 } from 'lucide-react';
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import type { DeletionTargets, QualityClass } from '../../api/types';
import AlbumCard, { AlbumGrid } from '../../components/AlbumCard';
import Button from '../../components/Button';
import EmptyLibrary from '../../components/EmptyLibrary';
import EmptyState from '../../components/EmptyState';
import EndlessList from '../../components/EndlessList';
import DeletionDialog from '../../components/DeletionDialog';
import IconButton from '../../components/IconButton';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import ScanButton from '../../components/ScanButton';
import Select from '../../components/Select';
import SelectionBar, { BarAction } from '../../components/SelectionBar';
import { GridSkeleton } from '../../components/Skeleton';
import Tabs from '../../components/Tabs';
import { useSelection } from '../../hooks/useSelection';
import { useT } from '../../i18n/useT';
import {
  ALBUM_ORDERS,
  QUALITIES,
  uniqueAlbums,
  useAlbums,
  useGenres,
  type AlbumOrder,
} from './hooks';
import LibraryViews from './LibraryViews';

const ORDER_NAMES: Record<AlbumOrder, string> = {
  newest: 'album-order-newest',
  recent: 'album-order-recent',
  frequent: 'album-order-frequent',
  random: 'album-order-random',
  alphabeticalByName: 'album-order-by-name',
};

/** One of the known values of a query parameter; `null` for any other. */
function known<T extends string>(value: string | null, values: readonly T[]): T | null {
  return values.find((candidate) => candidate === value) ?? null;
}

export default function AlbumsPage() {
  const t = useT();
  // in the address: coming back from an album finds the same list
  const [params, setParams] = useSearchParams();
  const order = known(params.get('order'), ALBUM_ORDERS) ?? 'newest';
  const quality = known(params.get('quality'), QUALITIES);
  const genre = params.get('genre') || null;
  const albums = useAlbums(order, quality, genre);
  const genres = useGenres().data?.items.map(({ name }) => name) ?? [];
  // the address may name a genre the list does not have, or not yet
  if (genre && !genres.includes(genre)) genres.unshift(genre);
  const shown = uniqueAlbums(albums.data?.pages ?? []);
  const selection = useSelection(shown.map((album) => album.id));
  const [deleting, setDeleting] = useState<DeletionTargets | null>(null);

  const show = (next: {
    order?: AlbumOrder;
    quality?: QualityClass | null;
    genre?: string | null;
  }) => {
    const wanted = { order, quality, genre, ...next };
    setParams(
      {
        ...(wanted.order !== 'newest' && { order: wanted.order }),
        ...(wanted.quality && { quality: wanted.quality }),
        ...(wanted.genre && { genre: wanted.genre }),
      },
      { replace: true },
    );
  };

  return (
    <Page title={t('library-title')} actions={
        <>
          <ScanButton />
          {shown.length > 0 && !selection.active ? (
            <IconButton
              icon={ListChecks}
              label={t('select-button')}
              onClick={selection.start}
            />
          ) : null}
        </>
      }
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <LibraryViews view="albums" />
        <div className="flex max-w-full min-w-0 items-center gap-2">
          {genres.length > 0 ? (
            <Select
              label={t('genre-filter')}
              options={[
                { value: '', label: t('genre-any') },
                ...genres.map((name) => ({ value: name, label: name })),
              ]}
              value={genre ?? ''}
              onChange={(value) => show({ genre: value })}
              // as wide as its longest name otherwise
              className="w-48 shrink"
            />
          ) : null}
          <Select
            label={t('quality-filter')}
            options={[
              { value: 'any', label: t('quality-any') },
              ...QUALITIES.map((value) => ({ value, label: t(`quality-${value}`) })),
            ]}
            value={quality ?? 'any'}
            onChange={(value) => show({ quality: known(value, QUALITIES) })}
            className="shrink-0"
          />
        </div>
      </div>
      {/* the albums of a genre come by name */}
      {genre ? null : (
        <Tabs
          label={t('album-order')}
          options={ALBUM_ORDERS.map((value) => ({
            value,
            label: t(ORDER_NAMES[value]),
          }))}
          value={order}
          onChange={(value) => show({ order: value })}
        />
      )}

      {albums.isPending ? (
        <GridSkeleton cards={12} />
      ) : shown.length > 0 ? (
        <>
          <AlbumGrid>
            {shown.map((album) => (
              <AlbumCard key={album.id} album={album} selection={selection.item(album.id)} />
            ))}
          </AlbumGrid>
          <EndlessList
            hasMore={albums.hasNextPage}
            loading={albums.isFetchingNextPage}
            failed={albums.isFetchNextPageError}
            onMore={() => void albums.fetchNextPage()}
          />
        </>
      ) : albums.isError ? (
        <QueryError query={albums} />
      ) : quality || genre ? (
        <EmptyState
          title={t('albums-none-match')}
          action={
            <Button onClick={() => show({ quality: null, genre: null })}>
              {t('clear-filters-button')}
            </Button>
          }
        />
      ) : order === 'newest' || order === 'random' || order === 'alphabeticalByName' ? (
        <EmptyLibrary />
      ) : (
        // "recently played" and "frequent" of a library nobody listened to yet
        <EmptyState title={t('albums-none-played')} hint={t('albums-none-played-hint')} />
      )}
      {selection.active ? (
        <SelectionBar count={selection.ids.length} onCancel={selection.clear}>
          <BarAction
            icon={Trash2}
            label={t('delete-button')}
            disabled={selection.ids.length === 0}
            onClick={() => setDeleting({ albums: selection.ids, songs: [] })}
          />
        </SelectionBar>
      ) : null}
      <DeletionDialog
        targets={deleting}
        onClose={() => setDeleting(null)}
        onDeleted={selection.clear}
      />
    </Page>
  );
}
