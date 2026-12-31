import { Disc3, type LucideIcon } from 'lucide-react';
import { useState } from 'react';
import { coverArtUrl, coverSrcSet } from '../api/client';
import { useT } from '../i18n/useT';
import Icon from './Icon';

export type CoverSlot = 'thumb' | 'grid' | 'rail' | 'header';
export type CoverTag = 'hi-res' | 'lossy';

/** The width each slot is drawn at: the browser picks the file by it. */
const SIZES: Record<CoverSlot, string> = {
  thumb: '48px',
  grid: '(min-width: 1024px) 200px, (min-width: 600px) 170px, 45vw',
  rail: '160px',
  header: '260px',
};

const TAG_TEXTS: Record<CoverTag, string> = {
  'hi-res': 'cover-hi-res',
  lossy: 'cover-lossy',
};

const MAX_TAGS = 2;

interface CoverProps {
  slot: CoverSlot;
  /** Cover of the library. */
  id?: string | null;
  /** Picture that is not in the library. */
  src?: string | null;
  alt: string;
  tags?: CoverTag[];
  /** Shown without a picture. */
  icon?: LucideIcon;
  round?: boolean;
  className?: string;
}

/** A square cover; without a picture, or when it fails to load, an icon. */
export default function Cover({
  slot,
  id,
  src,
  alt,
  tags = [],
  icon = Disc3,
  round = false,
  className = '',
}: CoverProps) {
  const t = useT();
  const picture = id ? coverArtUrl(id, 300) : src || null;
  const [failed, setFailed] = useState<string | null>(null);
  const thumb = slot === 'thumb';
  const shape = round ? 'rounded-full' : thumb ? 'rounded-thumb' : 'rounded-control';
  return (
    <div
      className={`relative aspect-square shrink-0 overflow-hidden bg-surface-2 ${shape} ${
        thumb ? 'w-12' : 'w-full'
      } ${className}`}
    >
      {picture && picture !== failed ? (
        <img
          src={picture}
          srcSet={id ? coverSrcSet(id) : undefined}
          sizes={id ? SIZES[slot] : undefined}
          alt={alt}
          width={300}
          height={300}
          loading="lazy"
          decoding="async"
          onError={() => setFailed(picture)}
          className="size-full object-cover"
        />
      ) : (
        <div className="flex size-full items-center justify-center text-faint">
          <Icon icon={icon} size={thumb ? 20 : 24} />
        </div>
      )}
      {tags.length > 0 ? (
        <div className="absolute start-1.5 bottom-1.5 flex gap-1">
          {tags.slice(0, MAX_TAGS).map((tag) => (
            <span
              key={tag}
              className="flex h-5 items-center rounded-full bg-tag px-2 text-micro font-semibold text-tag-ink"
            >
              {t(TAG_TEXTS[tag])}
            </span>
          ))}
        </div>
      ) : null}
    </div>
  );
}
