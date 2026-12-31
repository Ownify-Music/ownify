import { useEffect, useRef, useState } from 'react';

interface RangeProps {
  label: string;
  /** The label stands next to the slider already. */
  labelHidden?: boolean;
  value: number;
  min: number;
  max: number;
  step: number;
  /** The value in words, shown above the slider. */
  format: (value: number) => string;
  /** May answer whether it was saved; a refused value goes back. */
  onSave: (value: number) => Promise<boolean> | void;
  disabled?: boolean;
}

/** A slider saved when it is let go. */
export default function Range({
  label,
  labelHidden = false,
  value,
  min,
  max,
  step,
  format,
  onSave,
  disabled = false,
}: RangeProps) {
  const [draft, setDraft] = useState(value);
  useEffect(() => setDraft(value), [value]);
  // letting go and leaving the slider both save, the same value only once
  const sent = useRef<number | null>(null);
  const change = (next: number) => {
    sent.current = null;
    setDraft(next);
  };
  const commit = async () => {
    if (draft === value || draft === sent.current) return;
    sent.current = draft;
    const saved = await onSave(draft);
    if (saved === false && sent.current === draft) change(value);
  };
  return (
    <label className="flex w-full flex-col gap-1">
      <span className="flex flex-wrap items-baseline justify-between gap-x-3 text-small">
        {labelHidden ? null : <span className="text-muted">{label}</span>}
        <span className="font-medium text-ink tabular-nums">{format(draft)}</span>
      </span>
      <input
        type="range"
        aria-label={labelHidden ? label : undefined}
        min={min}
        max={max}
        step={step}
        value={draft}
        disabled={disabled}
        aria-valuetext={format(draft)}
        onChange={(event) => change(Number(event.target.value))}
        onPointerUp={() => void commit()}
        onKeyUp={() => void commit()}
        onBlur={() => void commit()}
        className="h-8 w-full accent-accent disabled:opacity-50"
      />
    </label>
  );
}
