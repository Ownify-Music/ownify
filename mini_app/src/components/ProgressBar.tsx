interface ProgressBarProps {
  percent: number;
  /** What progresses, for screen readers. */
  label: string;
  tone?: 'accent' | 'warn';
}

export default function ProgressBar({
  percent,
  label,
  tone = 'accent',
}: ProgressBarProps) {
  const clamped = Math.max(0, Math.min(100, Math.round(percent)));
  return (
    <div
      className="h-1.5 w-full overflow-hidden rounded-full bg-surface-3"
      role="progressbar"
      aria-label={label}
      aria-valuenow={clamped}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <div
        className={`h-full rounded-full transition-[width] duration-500 ease-linear ${
          tone === 'warn' ? 'bg-warn' : 'bg-accent'
        }`}
        style={{ width: `${clamped}%` }}
      />
    </div>
  );
}
