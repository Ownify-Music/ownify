import { X, type LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';
import { useT } from '../i18n/useT';
import Icon from './Icon';

/**
 * What can be done with the chosen things. The last child of a page: it sticks
 * to the lower edge while the page scrolls and covers nothing at its end.
 */
export default function SelectionBar({
  count,
  onCancel,
  children,
}: {
  count: number;
  onCancel: () => void;
  /** `BarAction`s. */
  children: ReactNode;
}) {
  const t = useT();
  const text = t('selection-count', { count });
  return (
    <div
      role="toolbar"
      aria-label={text}
      className="sticky bottom-3 z-10 flex w-full animate-rise items-center gap-1 self-center rounded-card bg-ink p-1.5 text-bg shadow-floating @medium:w-auto @medium:min-w-105"
    >
      <BarAction icon={X} label={t('cancel-button')} iconOnly onClick={onCancel} />
      <span aria-live="polite" className="min-w-0 flex-1 text-small font-medium">
        {text}
      </span>
      {children}
    </div>
  );
}

/** A button of the bar; where the bar is narrow only its icon shows. */
export function BarAction({
  icon,
  label,
  iconOnly = false,
  disabled = false,
  onClick,
}: {
  icon: LucideIcon;
  label: string;
  iconOnly?: boolean;
  disabled?: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      disabled={disabled}
      onClick={onClick}
      className="flex min-h-10 min-w-10 shrink-0 items-center justify-center gap-2 rounded-control px-2.5 text-small font-medium transition-opacity duration-150 hover:opacity-80 disabled:opacity-40"
    >
      <Icon icon={icon} />
      {iconOnly ? null : <span className="hidden @medium:inline">{label}</span>}
    </button>
  );
}
