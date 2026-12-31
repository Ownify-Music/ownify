import type { LucideIcon } from 'lucide-react';

interface IconProps {
  icon: LucideIcon;
  size?: 16 | 20 | 24;
  /** What the icon says when no text next to it does. */
  label?: string;
  className?: string;
}

/** An icon in the colour of its text. */
export default function Icon({
  icon: Glyph,
  size = 20,
  label,
  className = '',
}: IconProps) {
  return (
    <Glyph
      size={size}
      strokeWidth={1.75}
      className={`shrink-0 ${className}`}
      {...(label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': true })}
    />
  );
}

/** An icon that points along the text (chevrons, arrows): mirrored in right-to-left. */
export function DirectionalIcon({ className = '', ...props }: IconProps) {
  return <Icon {...props} className={`rtl:-scale-x-100 ${className}`} />;
}
