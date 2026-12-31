import type { ReactNode } from 'react';
import type { Tone } from '../extensions/types';
import { TONE_SOFT } from './tone';

/** A short fact in the colour of its meaning. */
export default function Chip({
  tone = 'idle',
  children,
}: {
  tone?: Tone;
  children: ReactNode;
}) {
  return (
    <span
      className={`inline-flex min-h-6 max-w-full shrink-0 items-center rounded-full px-2.5 py-0.5 text-caption font-semibold transition-colors duration-150 ${TONE_SOFT[tone]}`}
    >
      <span data-truncate dir="auto" className="truncate">
        {children}
      </span>
    </span>
  );
}
