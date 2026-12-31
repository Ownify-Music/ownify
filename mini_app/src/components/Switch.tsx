interface SwitchProps {
  /** Id of the element that names the switch. */
  labelledBy: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
}

export default function Switch({
  labelledBy,
  checked,
  onChange,
  disabled = false,
}: SwitchProps) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-labelledby={labelledBy}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      // the visible switch is lower than a finger: the area around it counts
      className={`relative h-7 w-11.5 shrink-0 rounded-full transition-colors duration-150 before:absolute before:-inset-2 before:content-[''] disabled:opacity-50 ${
        checked ? 'bg-accent' : 'bg-surface-3'
      }`}
    >
      <span
        className={`absolute top-0.75 size-5.5 rounded-full bg-surface shadow-raised transition-[inset-inline-start] duration-150 ${
          checked ? 'start-5.25' : 'start-0.75'
        }`}
      />
    </button>
  );
}
