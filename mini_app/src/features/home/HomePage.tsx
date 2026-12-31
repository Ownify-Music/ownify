import { useQuery } from '@tanstack/react-query';
import { HardDrive } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { tmaGet } from '../../api/client';
import { useRequestTitle } from '../../api/requestTitle';
import type { LibraryStats, QueueItem, TmaAlbumList, TmaMe } from '../../api/types';
import { AlbumRail } from '../../components/AlbumCard';
import Chip from '../../components/Chip';
import Card, { MoreLink, Section, Tile, TileMore } from '../../components/Card';
import EmptyLibrary from '../../components/EmptyLibrary';
import Icon from '../../components/Icon';
import Page from '../../components/Page';
import ProgressBar from '../../components/ProgressBar';
import { Skeleton } from '../../components/Skeleton';
import StatGrid from '../../components/StatGrid';
import StatusChip from '../../components/StatusChip';
import { extensionHomeTiles } from '../../extensions';
import type { TileSpan } from '../../extensions/types';
import { useMe } from '../../hooks/useMe';
import { useQueue } from '../../hooks/useQueue';
import { useTmaUser } from '../../hooks/useTmaUser';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';
import ChecksTile from './ChecksTile';
import WeeklyAlbumTile from './WeeklyAlbumTile';

const NEWEST = 12;
const SHOWN_REQUESTS = 3;
const QUEUE_POLL_MS = 10_000;

/**
 * The least width of a tile in a row of the medium and the wide grid. The tiles
 * of a row grow to its end, so a tile that is not there leaves no hole.
 */
const SPANS: Record<TileSpan, string> = {
  w2: '@medium:basis-[calc(50%-6px)] @expanded:basis-[calc(33%-8px)]',
  w3: '@medium:basis-[calc(50%-6px)] @expanded:basis-[calc(50%-6px)]',
  w4: '@expanded:basis-[calc(66%-8px)]',
  w6: '',
};

/** A place in the grid; a tile that shows nothing takes none. */
function Place({ span, children }: { span: TileSpan; children: ReactNode }) {
  return (
    <div className={`min-w-0 grow basis-full empty:hidden ${SPANS[span]}`}>{children}</div>
  );
}

function LibraryTile({ library }: { library: TmaMe['library'] }) {
  const t = useT();
  if (!library) {
    return (
      <Card className="flex h-full flex-col gap-1.5">
        <h2 className="text-card-title text-ink">{t('home-library-unavailable')}</h2>
        <p className="text-small text-muted">{t('home-library-unavailable-hint')}</p>
      </Card>
    );
  }
  if (library.albums === 0) {
    return (
      <Card>
        <EmptyLibrary />
      </Card>
    );
  }
  return (
    <Card className="flex h-full flex-col gap-2.5">
      <h2 className="text-card-title text-ink">{t('library-title')}</h2>
      <StatGrid
        stats={[
          { label: t('stat-artists', { count: library.artists }), value: library.artists },
          { label: t('stat-albums', { count: library.albums }), value: library.albums },
          { label: t('stat-tracks', { count: library.tracks }), value: library.tracks },
        ]}
      />
      <LibraryFacts />
      <span className="mt-auto">
        <MoreLink to="/library">{t('open')}</MoreLink>
      </span>
    </Card>
  );
}

/** Size, lyrics and genres: they come later than the numbers, or not at all. */
function LibraryFacts() {
  const t = useT();
  const format = useFormat();
  const stats = useQuery({
    queryKey: ['stats'],
    queryFn: () => tmaGet<LibraryStats>('/stats'),
    staleTime: 60_000,
    retry: false,
  }).data;
  if (!stats) return null;
  const { size_bytes: size, lyrics, genres } = stats;
  return (
    <>
      <div className="flex flex-col gap-0.5 text-small text-muted empty:hidden">
        {size !== null ? <p>{t('stats-size', { size: format.size(size) })}</p> : null}
        {lyrics ? (
          <p>
            {t('stats-lyrics', { translated: lyrics.translated, synced: lyrics.synced })}
          </p>
        ) : null}
      </div>
      {genres && genres.length > 0 ? (
        <div className="flex flex-wrap gap-x-1.5">
          {genres.map(({ name }) => (
            <Link
              key={name}
              to={`/library?genre=${encodeURIComponent(name)}`}
              className="inline-flex min-h-8 max-w-full items-center"
            >
              <Chip>{name}</Chip>
            </Link>
          ))}
        </div>
      ) : null}
    </>
  );
}

function ProgressTile({ items }: { items: QueueItem[] | undefined }) {
  const t = useT();
  const format = useFormat();
  const title = useRequestTitle();
  return (
    <Tile to="/queue">
      <h2 className="flex items-baseline justify-between gap-3 text-card-title text-ink">
        {t('home-in-progress')}
        {items && items.length > 0 ? (
          <span className="text-small text-muted tabular-nums">
            {format.number(items.length)}
          </span>
        ) : null}
      </h2>
      {items === undefined ? (
        <Skeleton className="h-10" />
      ) : items.length === 0 ? (
        <p className="text-small text-muted">
          {t('queue-empty-title')}. {t('queue-empty-hint')}
        </p>
      ) : (
        <ul className="flex flex-col gap-2.5">
          {items.slice(0, SHOWN_REQUESTS).map((item) => (
            <li key={item.request_id} className="flex min-w-0 flex-col gap-1.5">
              <span className="flex items-center justify-between gap-2">
                <bdi data-truncate className="min-w-0 truncate text-small text-ink">
                  {title(item)}
                </bdi>
                <StatusChip status={item.status} />
              </span>
              {item.percent !== null ? (
                <ProgressBar percent={item.percent} label={title(item)} />
              ) : null}
            </li>
          ))}
        </ul>
      )}
      <TileMore>{t('home-open-queue')}</TileMore>
    </Tile>
  );
}

function NewestAlbums() {
  const t = useT();
  const newest = useQuery({
    queryKey: ['albums', 'rail'],
    queryFn: () => tmaGet<TmaAlbumList>(`/albums?type=newest&size=${NEWEST}&offset=0`),
    staleTime: 60_000,
  });
  // the library tile says why there is nothing
  if (newest.isError || newest.data?.items.length === 0) return null;
  return (
    <Section
      title={t('home-newest')}
      more={<MoreLink to="/library">{t('home-all-albums')}</MoreLink>}
    >
      {newest.isPending ? (
        <div className="flex gap-3.5 overflow-hidden">
          {Array.from({ length: 6 }, (_, index) => (
            <Skeleton key={index} className="aspect-square w-33 shrink-0 @expanded:w-40" />
          ))}
        </div>
      ) : (
        <AlbumRail albums={newest.data.items} />
      )}
    </Section>
  );
}

/** A glance at the library, at what happens now and what needs the user. */
export default function HomePage() {
  const t = useT();
  const user = useTmaUser();
  const me = useMe();
  const queue = useQueue(QUEUE_POLL_MS);
  const name = me.data?.user.first_name || user?.first_name;
  const [first, ...rest] = extensionHomeTiles();

  return (
    <Page title={name ? t('home-greeting', { name }) : 'Ownify'}>
      <div className="flex flex-wrap gap-3">
        <Place span="w4">
          {me.data ? <LibraryTile library={me.data.library} /> : <Skeleton className="h-32" />}
        </Place>
        {/* what needs the user stands beside the library */}
        {first ? (
          <Place span={first.span}>
            <first.component />
          </Place>
        ) : null}
        {me.data?.disk_low ? (
          <Place span="w2">
            <Tile to="/settings?show=storage">
              <h2 className="flex items-center gap-2 text-card-title text-warn">
                <Icon icon={HardDrive} size={20} />
                {t('storage-title')}
              </h2>
              <p className="text-small text-muted">{t('disk-low-title')}</p>
              <TileMore>{t('open')}</TileMore>
            </Tile>
          </Place>
        ) : null}
        <Place span="w3">
          <ProgressTile items={queue.data?.items} />
        </Place>
        <Place span="w3">
          <WeeklyAlbumTile />
        </Place>
        {me.data?.is_admin ? (
          <Place span="w3">
            <ChecksTile />
          </Place>
        ) : null}
        {rest.map(({ key, span, component: Block }) => (
          <Place key={key} span={span}>
            <Block />
          </Place>
        ))}
      </div>
      {me.data?.library ? <NewestAlbums /> : null}
    </Page>
  );
}
