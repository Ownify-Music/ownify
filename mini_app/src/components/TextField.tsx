import { useId, type KeyboardEvent } from 'react';

interface TextFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  maxLength?: number;
  autoFocus?: boolean;
  placeholder?: string;
  /** Enter: the text is one line, however long. */
  onEnter?: () => void;
}

/** A line of text: it wraps and grows, but has no line breaks of its own. */
export default function TextField({
  label,
  value,
  onChange,
  maxLength,
  autoFocus = false,
  placeholder,
  onEnter,
}: TextFieldProps) {
  const id = useId();
  const onKeyDown = (event: KeyboardEvent) => {
    // an input method uses Enter for itself
    if (event.key !== 'Enter' || event.nativeEvent.isComposing) return;
    event.preventDefault();
    onEnter?.();
  };
  return (
    <div className="flex w-full flex-col gap-1">
      <label htmlFor={id} className="text-caption text-muted">
        {label}
      </label>
      <textarea
        id={id}
        // each text has its own direction, whatever the interface has
        dir="auto"
        rows={1}
        value={value}
        maxLength={maxLength}
        autoFocus={autoFocus}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value.replace(/\s*[\r\n]+\s*/g, ' '))}
        onKeyDown={onKeyDown}
        // 16 px: smaller text makes iOS zoom into the field
        className="field-sizing-content min-h-11 w-full resize-none rounded-control border border-line bg-surface px-3 py-2.5 text-[16px] text-ink outline-none placeholder:text-faint focus:outline-2 focus:outline-accent"
      />
    </div>
  );
}
