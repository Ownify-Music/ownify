import { useFormat } from '../i18n/format';

export interface Stat {
  label: string;
  value: number | null;
}

/** Big numbers with their names. */
export default function StatGrid({ stats }: { stats: Stat[] }) {
  const format = useFormat();
  return (
    <dl className="grid grid-cols-3 gap-3">
      {stats.map((stat) => (
        <div key={stat.label} className="flex min-w-0 flex-col-reverse justify-end gap-1">
          <dt className="text-caption hyphens-auto break-words text-muted">{stat.label}</dt>
          <dd className="font-display text-stat text-ink tabular-nums">
            {stat.value === null ? '—' : format.number(stat.value)}
          </dd>
        </div>
      ))}
    </dl>
  );
}

/** Named values, the name above the value. */
export function KeyValueGrid({ items }: { items: { label: string; value: string }[] }) {
  return (
    <dl className="grid grid-cols-2 gap-x-4 gap-y-2.5 @medium:grid-cols-4">
      {items.map((item) => (
        <div key={item.label} className="min-w-0">
          <dt className="text-caption hyphens-auto break-words text-muted">{item.label}</dt>
          <dd className="text-small break-words text-ink tabular-nums">{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}
