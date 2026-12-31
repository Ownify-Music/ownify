import { Check } from 'lucide-react';

/**
 * The mark of something that can be chosen. Only the picture: the row or the
 * card that holds it is the control, with `role="checkbox"`.
 */
export default function Checkbox({
  checked,
  round = false,
}: {
  checked: boolean;
  /** On a cover. */
  round?: boolean;
}) {
  return (
    <span
      aria-hidden
      className={`flex shrink-0 items-center justify-center border-2 ${
        round ? 'size-6.5 rounded-full' : 'size-5.5 rounded-[6px]'
      } ${
        checked ? 'border-accent bg-accent text-accent-ink' : 'border-faint bg-surface'
      }`}
    >
      {checked ? <Check size={16} strokeWidth={3} /> : null}
    </span>
  );
}
