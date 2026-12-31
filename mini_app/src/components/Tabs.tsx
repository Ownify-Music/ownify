export interface Option<T extends string> {
  value: T;
  label: string;
}

interface ChoiceProps<T extends string> {
  /** What is chosen here, for screen readers. */
  label: string;
  options: Option<T>[];
  value: T;
  onChange: (value: T) => void;
}

/** Pills that switch between lists; they scroll when they do not fit. */
export default function Tabs<T extends string>({
  label,
  options,
  value,
  onChange,
}: ChoiceProps<T>) {
  return (
    <div
      role="group"
      aria-label={label}
      className="no-scrollbar -mx-4 flex gap-1.5 overflow-x-auto px-4 py-0.5 @medium:mx-0 @medium:flex-wrap @medium:px-0"
    >
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={option.value === value}
          onClick={() => onChange(option.value)}
          className={`min-h-8.5 shrink-0 rounded-full px-3.5 text-small font-medium transition-colors duration-150 ${
            option.value === value
              ? 'bg-ink text-bg'
              : 'bg-surface-2 text-muted hover:text-ink'
          }`}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

/** Two to four values of a setting or a view, one of them raised. */
export function SegmentedControl<T extends string>({
  label,
  options,
  value,
  onChange,
  disabled = false,
}: ChoiceProps<T> & { disabled?: boolean }) {
  return (
    <div
      role="group"
      aria-label={label}
      className="inline-flex max-w-full flex-wrap gap-1 self-start rounded-control bg-surface-2 p-1"
    >
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          disabled={disabled}
          aria-pressed={option.value === value}
          onClick={() => {
            if (option.value !== value) onChange(option.value);
          }}
          className={`min-h-8 flex-1 rounded-thumb px-3 text-small font-medium whitespace-nowrap transition-colors duration-150 disabled:opacity-50 ${
            option.value === value
              ? 'bg-surface text-ink shadow-raised'
              : 'text-muted hover:text-ink'
          }`}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
