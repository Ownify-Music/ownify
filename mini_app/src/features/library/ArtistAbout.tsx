import { MicVocal } from 'lucide-react';
import { useLayoutEffect, useRef, useState } from 'react';
import { artistPath } from '../../api/paths';
import type { ArtistBiography, ArtistProfile, SimilarArtist } from '../../api/types';
import Button from '../../components/Button';
import Card, { Section } from '../../components/Card';
import Chip from '../../components/Chip';
import Cover from '../../components/Cover';
import ListRow, { ListCard } from '../../components/ListRow';
import { Skeleton } from '../../components/Skeleton';
import { openExternal } from '../../surroundings/openExternal';
import { useT } from '../../i18n/useT';
import { useArtistAbout } from './hooks';

/** The article's introduction: four lines, the rest on a tap. */
function Biography({ biography }: { biography: ArtistBiography }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [long, setLong] = useState(false);
  const text = useRef<HTMLParagraphElement>(null);

  // whether four lines are enough depends on the width of the page
  useLayoutEffect(() => {
    const element = text.current;
    if (!element || open) return;
    const measure = () => setLong(element.scrollHeight > element.clientHeight + 1);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, [biography.text, open]);

  return (
    <div className="flex flex-col items-start gap-2">
      <p
        ref={text}
        // the article may be in another language than the page
        lang={biography.language}
        dir="auto"
        data-truncate
        className={`w-full text-body whitespace-pre-line break-words text-ink ${
          open ? '' : 'line-clamp-4'
        }`}
      >
        {biography.text}
      </p>
      {long ? (
        <Button size="sm" onClick={() => setOpen(!open)}>
          {t(open ? 'show-less-button' : 'show-more-button')}
        </Button>
      ) : null}
    </div>
  );
}

/** Where the texts come from; their licence asks for it. */
function Credits({ profile }: { profile: ArtistProfile }) {
  const t = useT();
  const { biography, genres } = profile;
  return (
    <div className="flex flex-wrap items-center gap-x-3 text-caption text-muted">
      {biography ? (
        <a
          href={biography.url}
          target="_blank"
          rel="noopener noreferrer"
          onClick={(event) => {
            event.preventDefault();
            openExternal(biography.url);
          }}
          className="inline-flex min-h-8 items-center underline underline-offset-2"
        >
          <bdi>Wikipedia · {biography.license}</bdi>
        </a>
      ) : null}
      {genres.length > 0 ? (
        <span>{t('artist-genres-source', { source: 'MusicBrainz' })}</span>
      ) : null}
    </div>
  );
}

function Similar({ artists }: { artists: SimilarArtist[] }) {
  const t = useT();
  return (
    <Section title={t('artist-similar')}>
      <ListCard>
        {artists.map((artist) => (
          <ListRow
            key={artist.mbid}
            // one that is not in the library is looked for with its name
            to={
              artist.library_id
                ? artistPath(artist.library_id)
                : `/search?q=${encodeURIComponent(artist.name)}&all=1`
            }
            thumb={<Cover slot="thumb" icon={MicVocal} round alt="" />}
            title={artist.name}
            trailing={
              artist.library_id ? <Chip tone="ok">{t('artist-library-chip')}</Chip> : null
            }
          />
        ))}
      </ListCard>
    </Section>
  );
}

/** What is known about an artist; nothing at all when that is nothing. */
export default function ArtistAbout({ id }: { id: string }) {
  const t = useT();
  const { profile, waiting } = useArtistAbout(id);
  const known = profile && (profile.biography || profile.genres.length > 0);

  if (!known && !waiting) return null;
  return (
    <>
      <Section title={t('artist-about')}>
        <Card flat className="flex flex-col gap-3">
          {known ? (
            <>
              {profile.biography ? <Biography biography={profile.biography} /> : null}
              {profile.genres.length > 0 ? (
                <div lang="en" className="flex flex-wrap gap-1.5">
                  {profile.genres.map((genre) => (
                    <Chip key={genre}>{genre}</Chip>
                  ))}
                </div>
              ) : null}
              <Credits profile={profile} />
            </>
          ) : (
            <>
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-11/12" />
              <Skeleton className="h-4 w-3/5" />
            </>
          )}
        </Card>
      </Section>
      {profile && profile.similar.length > 0 ? <Similar artists={profile.similar} /> : null}
    </>
  );
}
