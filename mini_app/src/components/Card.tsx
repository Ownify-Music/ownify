import { ArrowRight } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { DirectionalIcon } from './Icon';

interface CardProps {
  children: ReactNode;
  /** Without the gradient: lists, tables, groups of settings. */
  flat?: boolean;
  /** Draws attention: a question that waits for the user. */
  warn?: boolean;
  className?: string;
}

export default function Card({
  children,
  flat = false,
  warn = false,
  className = '',
}: CardProps) {
  return (
    <section
      className={`rounded-card border bg-surface p-3.5 ${warn ? 'border-warn' : 'border-line'} ${
        flat ? '' : 'bg-card'
      } ${className}`}
    >
      {children}
    </section>
  );
}

/** "Open →": where a card or a section leads. */
export function MoreLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link
      to={to}
      className="inline-flex min-h-8 shrink-0 items-center gap-1 text-small font-medium text-accent"
    >
      {children}
      <DirectionalIcon icon={ArrowRight} size={16} />
    </Link>
  );
}

/** A card that is one link: its whole area opens the page. */
export function Tile({
  to,
  children,
  warn = false,
}: {
  to: string;
  children: ReactNode;
  /** Something here waits for the user. */
  warn?: boolean;
}) {
  return (
    <Link
      to={to}
      className={`flex h-full flex-col gap-2.5 rounded-card border bg-surface bg-card p-3.5 transition-colors duration-150 hover:border-faint ${
        warn ? 'border-warn' : 'border-line'
      }`}
    >
      {children}
    </Link>
  );
}

/** What a tile says at its end; the tile itself is the link. */
export function TileMore({ children }: { children: ReactNode }) {
  return (
    <span className="mt-auto inline-flex items-center gap-1 text-small font-medium text-accent">
      {children}
      <DirectionalIcon icon={ArrowRight} size={16} />
    </span>
  );
}

/** A heading with an optional link above some content. */
export function Section({
  title,
  more,
  children,
}: {
  title: string;
  more?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="flex min-w-0 flex-col gap-2.5">
      <div className="flex min-h-8 items-center justify-between gap-3">
        <h2 className="text-section text-ink">{title}</h2>
        {more}
      </div>
      {children}
    </section>
  );
}
