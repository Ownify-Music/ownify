import type { LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';
import Icon from './Icon';

interface FullStateProps {
  icon: LucideIcon;
  title: string;
  hint?: string;
  action?: ReactNode;
}

/** A message in the middle of the whole screen or page. */
export default function FullState({ icon, title, hint, action }: FullStateProps) {
  return (
    <div className="mx-auto flex min-h-full max-w-105 flex-col items-center justify-center gap-3 px-6 py-12 text-center">
      <span className="flex size-18 items-center justify-center rounded-card bg-surface-2 text-muted">
        <Icon icon={icon} size={24} />
      </span>
      <h1 className="text-section text-ink">{title}</h1>
      {hint ? <p className="text-small text-muted">{hint}</p> : null}
      {action ? <div className="pt-2">{action}</div> : null}
    </div>
  );
}
