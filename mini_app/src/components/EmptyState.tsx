import { Disc3, type LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';
import Icon from './Icon';

interface EmptyStateProps {
  icon?: LucideIcon;
  title: string;
  /** What will appear here, and how. */
  hint?: ReactNode;
  action?: ReactNode;
}

export default function EmptyState({ icon = Disc3, title, hint, action }: EmptyStateProps) {
  return (
    <div className="mx-auto flex max-w-105 flex-col items-center gap-2 px-4 py-10 text-center">
      <span className="mb-1 flex size-14 items-center justify-center rounded-card bg-surface-2 text-muted">
        <Icon icon={icon} size={24} />
      </span>
      <h2 className="text-section text-ink">{title}</h2>
      {hint ? <p className="text-small text-muted">{hint}</p> : null}
      {action ? <div className="pt-2">{action}</div> : null}
    </div>
  );
}
