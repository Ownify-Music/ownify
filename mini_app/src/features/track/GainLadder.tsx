import { GAIN_ZERO, gainBar } from './gainScale';

export interface Gain {
  label: string;
  gain: number;
  /** The gain as text. */
  text: string;
  /** The peak as text with its name, and whether it is over full scale. */
  peak: { label: string; text: string; over: boolean } | null;
}

/** How far a player turns the track up or down, around a zero line. */
export default function GainLadder({ gains }: { gains: Gain[] }) {
  return (
    <dl className="flex flex-col gap-3">
      {gains.map(({ label, gain, text, peak }) => {
        const bar = gainBar(gain);
        return (
          <div key={label} className="flex flex-col gap-1.5">
            <div className="flex flex-wrap items-baseline justify-between gap-x-3">
              <dt className="text-caption text-muted">{label}</dt>
              <dd className="text-small text-ink tabular-nums">
                <bdi>{text}</bdi>
              </dd>
            </div>
            <dd aria-hidden className="relative h-2 rounded-full bg-surface-2">
              <span
                className="absolute inset-y-0 rounded-full bg-accent"
                style={{ insetInlineStart: `${bar.start}%`, width: `${bar.width}%` }}
              />
              <span
                className="absolute -inset-y-1 w-px bg-faint"
                style={{ insetInlineStart: `${GAIN_ZERO}%` }}
              />
            </dd>
            {peak ? (
              <dd className={`text-caption ${peak.over ? 'text-warn' : 'text-muted'}`}>
                {peak.label}: <bdi className="tabular-nums">{peak.text}</bdi>
              </dd>
            ) : null}
          </div>
        );
      })}
    </dl>
  );
}
