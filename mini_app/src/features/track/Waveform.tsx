import { useId, useMemo, useRef, type KeyboardEvent, type PointerEvent } from 'react';
import { useT } from '../../i18n/useT';
import { keyTarget, moveEdge, wavePath, type Edge, type Span } from './span';

interface WaveformProps {
  peaks: number[];
  duration: number;
  span: Span;
  /** Where it plays now, ms. */
  at: number | null;
  /** A place in the track as it is read out. */
  time: (ms: number) => string;
  disabled: boolean;
  onChange: (span: Span) => void;
}

const LABELS = { start: 'trim-start', end: 'trim-end' } as const;

/** The track as a picture, with a handle at each end of what stays. */
export default function Waveform({
  peaks,
  duration,
  span,
  at,
  time,
  disabled,
  onChange,
}: WaveformProps) {
  const t = useT();
  const clip = useId();
  const area = useRef<HTMLDivElement>(null);
  const path = useMemo(() => wavePath(peaks), [peaks]);
  // between the finger and the handle when it was taken: it must not jump
  const grip = useRef(0);
  const share = (ms: number) => ms / duration;
  const x = (ms: number) => share(ms) * peaks.length;

  const under = (event: PointerEvent) => {
    const box = area.current?.getBoundingClientRect();
    return box ? ((event.clientX - box.left) / box.width) * duration : 0;
  };
  const handle = (edge: Edge) => ({
    role: 'slider',
    tabIndex: disabled ? -1 : 0,
    'aria-label': t(LABELS[edge]),
    'aria-valuemin': 0,
    'aria-valuemax': Math.round(duration),
    'aria-valuenow': span[edge],
    'aria-valuetext': time(span[edge]),
    'aria-disabled': disabled || undefined,
    style: { insetInlineStart: `${share(span[edge]) * 100}%` },
    onPointerDown: (event: PointerEvent<HTMLDivElement>) => {
      if (disabled || event.button !== 0) return;
      event.currentTarget.setPointerCapture(event.pointerId);
      grip.current = span[edge] - under(event);
    },
    onPointerMove: (event: PointerEvent<HTMLDivElement>) => {
      if (disabled || !event.currentTarget.hasPointerCapture(event.pointerId)) return;
      onChange(moveEdge(span, edge, under(event) + grip.current, duration));
    },
    onKeyDown: (event: KeyboardEvent) => {
      const to = keyTarget(event.key, event.shiftKey, span[edge], duration);
      if (disabled || to === null) return;
      event.preventDefault();
      onChange(moveEdge(span, edge, to, duration));
    },
  });

  // time runs from left to right in every language
  return (
    <div dir="ltr" className="px-4 select-none">
      <div ref={area} className="relative h-20">
        <svg
          aria-hidden
          viewBox={`0 0 ${peaks.length} 100`}
          preserveAspectRatio="none"
          className="absolute inset-0 size-full"
        >
          <clipPath id={clip}>
            <rect x={x(span.start)} y="0" width={x(span.end - span.start)} height="100" />
          </clipPath>
          <path d={path} className="fill-surface-3" />
          <rect
            x={x(span.start)}
            y="0"
            width={x(span.end - span.start)}
            height="100"
            className="fill-accent-soft"
          />
          <path d={path} clipPath={`url(#${clip})`} className="fill-accent" />
        </svg>
        {at === null ? null : (
          <span
            className="pointer-events-none absolute inset-y-0 w-0.5 -translate-x-1/2 bg-ink"
            style={{ insetInlineStart: `${share(at) * 100}%` }}
          />
        )}
        <div
          {...handle('start')}
          className="group absolute inset-y-0 flex w-8 -translate-x-full cursor-ew-resize touch-none justify-end outline-none"
        >
          <span className="w-2 rounded-s-small bg-accent ring-ink group-focus-visible:ring-2" />
        </div>
        <div
          {...handle('end')}
          className="group absolute inset-y-0 flex w-8 cursor-ew-resize touch-none justify-start outline-none"
        >
          <span className="w-2 rounded-e-small bg-accent ring-ink group-focus-visible:ring-2" />
        </div>
      </div>
    </div>
  );
}
