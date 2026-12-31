import { LoaderCircle, type LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';
import Icon from './Icon';

const VARIANTS = {
  primary: 'bg-accent text-accent-ink',
  secondary: 'bg-surface-2 text-ink hover:bg-surface-3',
  ghost: 'border border-line text-ink hover:bg-surface-2',
  danger: 'bg-bad text-bad-ink',
};

const SIZES = {
  md: 'min-h-10 rounded-control px-4 text-[14px]',
  sm: 'min-h-8 rounded-small px-3 text-small',
};

interface ButtonProps {
  children: ReactNode;
  variant?: keyof typeof VARIANTS;
  size?: keyof typeof SIZES;
  icon?: LucideIcon;
  /** Shows a spinner in place of the icon and takes no taps. */
  loading?: boolean;
  disabled?: boolean;
  type?: 'button' | 'submit';
  onClick?: () => void;
  className?: string;
}

export default function Button({
  children,
  variant = 'secondary',
  size = 'md',
  icon,
  loading = false,
  disabled = false,
  type = 'button',
  onClick,
  className = '',
}: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      onClick={onClick}
      className={`relative inline-flex shrink-0 items-center justify-center gap-2 py-1 text-center font-medium transition-colors duration-150 disabled:opacity-50 ${VARIANTS[variant]} ${SIZES[size]} ${className}`}
    >
      {loading ? (
        // without an icon the spinner lies over the text: the width stays
        <span className={icon ? '' : 'absolute inset-0 flex items-center justify-center'}>
          <LoaderCircle aria-hidden size={16} className="animate-spin" />
        </span>
      ) : icon ? (
        <Icon icon={icon} size={16} />
      ) : null}
      <span className={loading && !icon ? 'opacity-0' : ''}>{children}</span>
    </button>
  );
}
