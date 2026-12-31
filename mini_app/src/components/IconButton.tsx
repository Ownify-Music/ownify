import type { LucideIcon } from 'lucide-react';
import Icon, { DirectionalIcon } from './Icon';

interface IconButtonProps {
  icon: LucideIcon;
  /** What the button does: it has no text of its own. */
  label: string;
  onClick: () => void;
  disabled?: boolean;
  /** Points along the text: mirrored in right-to-left. */
  directional?: boolean;
  className?: string;
}

export default function IconButton({
  icon,
  label,
  onClick,
  disabled = false,
  directional = false,
  className = '',
}: IconButtonProps) {
  const Glyph = directional ? DirectionalIcon : Icon;
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={onClick}
      disabled={disabled}
      className={`flex size-10 shrink-0 items-center justify-center rounded-control text-ink transition-colors duration-150 hover:bg-surface-2 active:bg-surface-2 disabled:opacity-50 ${className}`}
    >
      <Glyph icon={icon} />
    </button>
  );
}
