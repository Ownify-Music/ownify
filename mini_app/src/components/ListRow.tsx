import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

interface ListRowProps {
  /** A `Cover` in the slot `thumb`. */
  thumb: ReactNode;
  title: string;
  /** Up to two lines of title: where the end of it tells releases apart. */
  longTitle?: boolean;
  subtitle?: ReactNode;
  /** More lines under the subtitle: tags, a progress bar. */
  children?: ReactNode;
  /** A chip or a button at the end. */
  trailing?: ReactNode;
  to?: string;
  /** The way there replaces the page: choosing another item beside a list. */
  replace?: boolean;
  selected?: boolean;
}

/** One item of a list: a picture, two lines, something at the end. */
export default function ListRow({
  thumb,
  title,
  longTitle = false,
  subtitle,
  children,
  trailing,
  to,
  replace = false,
  selected = false,
}: ListRowProps) {
  const body = (
    <>
      {thumb}
      <div className="min-w-0 flex-1">
        <bdi
          data-truncate
          className={`text-body font-[560] text-ink ${longTitle ? 'line-clamp-2' : 'block truncate'}`}
        >
          {title}
        </bdi>
        {subtitle ? (
          <div data-truncate className="truncate text-caption text-muted">
            {subtitle}
          </div>
        ) : null}
        {children}
      </div>
    </>
  );
  const look = `rounded-control p-2.5 transition-colors duration-150 ${
    selected ? 'bg-accent-soft' : to ? 'hover:bg-surface-2' : ''
  }`;
  return (
    <div className={`flex items-center gap-3 ${look}`}>
      {to ? (
        <Link
          to={to}
          replace={replace}
          aria-current={selected || undefined}
          className="flex min-w-0 flex-1 items-center gap-3"
        >
          {body}
        </Link>
      ) : (
        <div className="flex min-w-0 flex-1 items-center gap-3">{body}</div>
      )}
      {trailing}
    </div>
  );
}

/** A card of `ListRow`s. */
export function ListCard({ children }: { children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5 rounded-card border border-line bg-surface p-1.5">
      {children}
    </div>
  );
}
