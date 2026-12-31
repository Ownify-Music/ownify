import { Music, Plus, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useDebounced } from '../../hooks/useDebounced';
import { useAlbum, useLibrarySearch } from '../../hooks/useLibrary';
import {
  Button,
  Cover,
  IconButton,
  ListCard,
  ListRow,
  RowsSkeleton,
  SearchField,
  SegmentedControl,
  Sheet,
  useT,
} from '../../ui';
import { useRecentAlbums } from './radar';

export type BasisKind = 'recent' | 'album' | 'tracks';

export interface Song {
  id: string;
  artist: string;
  title: string;
}

/** What a selection starts from. */
export interface Basis {
  kind: BasisKind;
  albumId: string | null;
  songs: Song[];
}

export const MOST_SONGS = 10;

/** The basis as the module's container takes it; `null` while it is incomplete. */
export function basisParams({ kind, albumId, songs }: Basis): Record<string, unknown> | null {
  if (kind === 'album') return albumId ? { basis: kind, album_id: albumId } : null;
  if (kind === 'tracks') {
    const tracks = songs.map(({ artist, title }) => ({ artist, title }));
    return tracks.length > 0 ? { basis: kind, tracks } : null;
  }
  return { basis: kind };
}

/** A sheet to find an album or a song of the library in. */
function ChoiceSheet({
  what,
  open,
  onClose,
  onAlbum,
  onSong,
}: {
  what: 'album' | 'song';
  open: boolean;
  onClose: () => void;
  onAlbum: (id: string) => void;
  onSong: (song: Song) => void;
}) {
  const t = useT();
  const [words, setWords] = useState('');
  const query = useDebounced(words.trim());
  useEffect(() => {
    if (!open) setWords('');
  }, [open]);
  const found = useLibrarySearch(open ? query : '');
  const recent = useRecentAlbums(open && what === 'album');
  const typed = query !== '' && found.data;
  const albums = typed ? found.data.albums : (recent.data?.items ?? []);
  const songs = typed ? found.data.songs : [];
  const items =
    what === 'album'
      ? albums.map((album) => ({
          id: album.id,
          title: album.name || t('unknown'),
          artist: album.artist,
          cover: album.cover_art_id,
          pick: () => onAlbum(album.id),
        }))
      : songs.map((song) => ({
          id: song.id,
          title: song.title || t('unknown'),
          artist: song.artist,
          cover: null,
          pick: () => onSong(song),
        }));
  const title = t(what === 'album' ? 'discovery-find-album' : 'discovery-find-track');
  return (
    <Sheet open={open} title={title} onClose={onClose}>
      <div className="sticky top-0 z-10 flex bg-surface pb-2">
        <SearchField value={words} onChange={setWords} placeholder={t('picker-search')} />
      </div>
      <ul className="flex flex-col gap-0.5">
        {items.map((item) => (
          <li key={item.id}>
            <button
              type="button"
              onClick={() => {
                item.pick();
                onClose();
              }}
              className="flex w-full items-center gap-3 rounded-control p-2 text-start hover:bg-surface-2"
            >
              <Cover
                slot="thumb"
                id={item.cover}
                icon={what === 'song' ? Music : undefined}
                alt=""
              />
              <span className="min-w-0 flex-1">
                <bdi className="block truncate text-body font-medium text-ink" data-truncate>
                  {item.title}
                </bdi>
                <bdi className="block truncate text-caption text-muted" data-truncate>
                  {item.artist}
                </bdi>
              </span>
            </button>
          </li>
        ))}
      </ul>
      {typed && !found.isFetching && items.length === 0 ? (
        <p className="py-6 text-center text-small text-muted">{t('picker-nothing')}</p>
      ) : null}
    </Sheet>
  );
}

function AlbumChoice({ id, onChange }: { id: string | null; onChange: () => void }) {
  const t = useT();
  const album = useAlbum(id);
  if (id === null) {
    return (
      <Button icon={Plus} onClick={onChange} className="self-start">
        {t('discovery-choose-album-button')}
      </Button>
    );
  }
  if (album.isPending) return <RowsSkeleton rows={1} />;
  return (
    <ListCard>
      <ListRow
        thumb={<Cover slot="thumb" id={album.data?.cover_art_id} alt="" />}
        title={album.data?.name || t('unknown')}
        subtitle={<bdi>{album.data?.artist}</bdi>}
        trailing={
          <Button size="sm" onClick={onChange}>
            {t('discovery-change-button')}
          </Button>
        }
      />
    </ListCard>
  );
}

function SongChoice({
  songs,
  onAdd,
  onRemove,
}: {
  songs: Song[];
  onAdd: () => void;
  onRemove: (id: string) => void;
}) {
  const t = useT();
  return (
    <div className="flex flex-col gap-2.5">
      {songs.length > 0 ? (
        <ListCard>
          {songs.map((song) => (
            <ListRow
              key={song.id}
              thumb={<Cover slot="thumb" icon={Music} alt="" />}
              title={song.title}
              subtitle={<bdi>{song.artist}</bdi>}
              trailing={
                <IconButton
                  icon={X}
                  label={t('discovery-remove', { title: song.title })}
                  onClick={() => onRemove(song.id)}
                />
              }
            />
          ))}
        </ListCard>
      ) : null}
      {songs.length < MOST_SONGS ? (
        <Button icon={Plus} onClick={onAdd} className="self-start">
          {t('discovery-add-track-button')}
        </Button>
      ) : null}
    </div>
  );
}

/** Chooses what the next selection starts from. */
export default function BasisPicker({
  basis,
  onChange,
}: {
  basis: Basis;
  onChange: (basis: Basis) => void;
}) {
  const t = useT();
  const [open, setOpen] = useState(false);
  return (
    <section className="flex flex-col gap-2.5">
      <SegmentedControl
        label={t('discovery-basis')}
        options={(['recent', 'album', 'tracks'] as const).map((kind) => ({
          value: kind,
          label: t(`discovery-basis-${kind}`),
        }))}
        value={basis.kind}
        onChange={(kind) => onChange({ ...basis, kind })}
      />
      {basis.kind === 'album' ? (
        <AlbumChoice id={basis.albumId} onChange={() => setOpen(true)} />
      ) : null}
      {basis.kind === 'tracks' ? (
        <SongChoice
          songs={basis.songs}
          onAdd={() => setOpen(true)}
          onRemove={(id) =>
            onChange({ ...basis, songs: basis.songs.filter((song) => song.id !== id) })
          }
        />
      ) : null}
      <ChoiceSheet
        what={basis.kind === 'tracks' ? 'song' : 'album'}
        open={open}
        onClose={() => setOpen(false)}
        onAlbum={(albumId) => onChange({ ...basis, albumId })}
        onSong={({ id, artist, title }) => {
          if (basis.songs.some((song) => song.id === id)) return;
          onChange({ ...basis, songs: [...basis.songs, { id, artist, title }] });
        }}
      />
    </section>
  );
}
