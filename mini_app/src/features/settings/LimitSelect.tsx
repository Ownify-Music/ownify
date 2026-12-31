import Select from '../../components/Select';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';

/** The limits a person has, by their names in the answers of the backend. */
export const LIMIT_NAMES = [
  'requests_per_day',
  'active_requests',
  'llm_tokens_per_day',
] as const;

/** Of everybody together, in dollars; the others count for one person. */
export const BUDGET = 'llm_daily_budget_usd';

export type LimitName = (typeof LIMIT_NAMES)[number] | typeof BUDGET;

export const LIMIT_TEXTS: Record<LimitName, { title: string; hint?: string }> = {
  requests_per_day: { title: 'limit-requests', hint: 'limit-requests-hint' },
  active_requests: { title: 'limit-active' },
  llm_tokens_per_day: { title: 'limit-tokens', hint: 'limit-tokens-hint' },
  [BUDGET]: { title: 'limit-budget', hint: 'server-budget-hint' },
};

const NUMBERS: Record<LimitName, number[]> = {
  requests_per_day: [3, 5, 10, 20, 50, 100],
  active_requests: [1, 2, 3, 5, 10, 20],
  [BUDGET]: [1, 2, 5, 10, 20, 50],
  llm_tokens_per_day: [20_000, 50_000, 100_000, 200_000, 500_000, 1_000_000],
};
const AS_SERVER = 'server';

/** The numbers to choose from: 0 is no limit, one that is set is among them. */
export function numbersFor(name: LimitName, value: number | null): number[] {
  const numbers = new Set([0, ...NUMBERS[name], value ?? 0]);
  return [...numbers].sort((a, b) => a - b);
}

/** A limit; `ofServer` adds "as for everyone", which is `null`. */
export default function LimitSelect({
  name,
  value,
  ofServer,
  onChange,
}: {
  name: LimitName;
  value: number | null;
  ofServer?: number;
  onChange: (value: number | null) => void;
}) {
  const t = useT();
  const format = useFormat();
  const text = (number: number) =>
    number === 0
      ? t('limit-none')
      : name === BUDGET
        ? format.money(number)
        : format.number(number);
  const options = numbersFor(name, value).map((number) => ({
    value: String(number),
    label: text(number),
  }));
  if (ofServer !== undefined) {
    options.unshift({
      value: AS_SERVER,
      label: t('limit-as-server', { value: text(ofServer) }),
    });
  }
  return (
    <Select
      label={t(LIMIT_TEXTS[name].title)}
      options={options}
      value={value === null ? AS_SERVER : String(value)}
      onChange={(chosen) => onChange(chosen === AS_SERVER ? null : Number(chosen))}
    />
  );
}
