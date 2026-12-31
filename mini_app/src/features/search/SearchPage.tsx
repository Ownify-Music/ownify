import { MicVocal, Music, Search } from 'lucide-react';
import { Fragment, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { albumPath, artistPath, trackPath } from '../../api/paths';
import { isLink, MIN_QUERY_LENGTH, MAX_QUERY_LENGTH, MAX_INPUT_LENGTH, isSearchable } from '../../api/search';
import type { TmaSearchResults } from '../../api/types';
import Button from '../../components/Button';
import { Section } from '../../components/Card';
import Cover from '../../components/Cover';
import EmptyState from '../../components/EmptyState';
import ListRow, { ListCard } from '../../components/ListRow';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import SearchField from '../../components/SearchField';
import { RowsSkeleton } from '../../components/Skeleton';
import Slot from '../../components/Slot';
import { slotComponents } from '../../extensions';
import { useDebounced } from '../../hooks/useDebounced';
import { useLibrarySearch } from '../../hooks/useLibrary';
import { useT } from '../../i18n/useT';

const FIELD_ID = 'search';

/** What the result is and whose, the names apart from the words around them. */
function line(kind: string, ...parts: (string | number | null)[]) {
  return (
    <>
      {kind}
      {parts.filter(Boolean).map((part, index) => (
        <Fragment key={index}>
          {' · '}
          <bdi>{part}</bdi>
        </Fragment>
      ))}
    </>
  );
}

function LibraryResults({ results }: { results: TmaSearchResults }) {
  const t = useT();
  const { artists, albums, songs } = results;
  if (artists.length + albums.length + songs.length === 0) {
    return <p className="text-small text-muted">{t('search-none-in-library')}</p>;
  }
  return (
    <ListCard>
      {artists.map((artist) => (
        <ListRow
          key={`artist-${artist.id}`}
          to={artistPath(artist.id)}
          thumb={
            <Cover slot="thumb" id={artist.cover_art_id} icon={MicVocal} round alt="" />
          }
          title={artist.name || t('unknown')}
          subtitle={line(
            t('search-kind-artist'),
            t('album-count', { count: artist.album_count ?? 0 }),
          )}
        />
      ))}
      {albums.map((album) => (
        <ListRow
          key={`album-${album.id}`}
          to={albumPath(album.id)}
          thumb={<Cover slot="thumb" id={album.cover_art_id} alt="" />}
          title={album.name || t('unknown')}
          subtitle={line(t('album-label'), album.artist, album.year)}
        />
      ))}
      {songs.map((song) => (
        <ListRow
          key={`song-${song.id}`}
          to={trackPath(song.album_id, song.id)}
          thumb={<Cover slot="thumb" icon={Music} alt="" />}
          title={song.title || t('unknown')}
          subtitle={line(t('search-kind-song'), song.artist, song.album)}
        />
      ))}
    </ListCard>
  );
}

/**
 * Search of the library while typing. What is submitted also goes to the
 * `search.results` slot, so an extension may add results of its own or act on
 * a pasted link.
 */
export default function SearchPage() {
  const t = useT();
  // in the address: coming back from an album finds the same results. A link
  // never gets there: opening the page again must not send it again
  const [params, setParams] = useSearchParams();
  const [input, setInput] = useState(params.get('q') ?? '');
  const [submitted, setSubmitted] = useState(params.has('all') ? input : '');
  const typed = input.trim();
  const query = useDebounced(typed);
  const library = useLibrarySearch(query);
  // read while rendering: the enabled extensions are known by then
  const extended = slotComponents('search.results').length > 0;
  const link = isLink(typed);
  const tooLong = !link && typed.length > MAX_QUERY_LENGTH;

  useEffect(() => {
    const kept = isLink(query) ? '' : query;
    const all = kept !== '' && kept === submitted;
    if (kept === (params.get('q') ?? '') && all === params.has('all')) return;
    setParams({ ...(kept && { q: kept }), ...(all && { all: '1' }) }, { replace: true });
  }, [query, submitted, params, setParams]);

  // "/" goes to the field, as on many sites
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (event.key !== '/' || target.closest('input, textarea, select')) return;
      event.preventDefault();
      document.getElementById(FIELD_ID)?.focus();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const submit = () => {
    if (tooLong || (!link && typed.length < MIN_QUERY_LENGTH)) return;
    setSubmitted(typed);
    // the keyboard of a phone hides the results
    (document.activeElement as HTMLElement | null)?.blur();
  };

  return (
    <Page title={t('nav-search')} width="text">
      <form
        role="search"
        className="flex items-center gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
      >
        <SearchField
          id={FIELD_ID}
          value={input}
          onChange={setInput}
          placeholder={t(extended ? 'search-field-links' : 'search-field')}
          maxLength={MAX_INPUT_LENGTH}
        />
        {extended ? (
          <Button type="submit" variant="primary" className="min-h-11">
            {t(link ? 'search-send-link-button' : 'search-button')}
          </Button>
        ) : null}
      </form>

      {tooLong ? (
        <p className="text-small text-muted">
          {t('search-too-long', { max: MAX_QUERY_LENGTH })}
        </p>
      ) : !link && typed.length > 0 && typed.length < MIN_QUERY_LENGTH ? (
        <p className="text-small text-muted">
          {t('search-too-short', { min: MIN_QUERY_LENGTH })}
        </p>
      ) : null}

      {isSearchable(query) && isSearchable(typed) ? (
        <Section title={t('search-in-library')}>
          {library.isPending ? (
            <RowsSkeleton rows={3} />
          ) : library.isError ? (
            <QueryError query={library} />
          ) : (
            <LibraryResults results={library.data} />
          )}
        </Section>
      ) : extended ? null : (
        <EmptyState
          icon={Search}
          title={t('search-empty-title')}
          hint={t(link ? 'search-link-hint' : 'search-empty-hint')}
        />
      )}

      {typed === '' || typed === submitted ? (
        <Slot name="search.results" query={typed} />
      ) : null}
    </Page>
  );
}
