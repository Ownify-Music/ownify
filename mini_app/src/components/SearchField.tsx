import { Search, X } from 'lucide-react';
import { useRef } from 'react';
import { useT } from '../i18n/useT';
import Icon from './Icon';

interface SearchFieldProps {
  value: string;
  onChange: (value: string) => void;
  /** Says what can be searched; also the field's name. */
  placeholder: string;
  maxLength?: number;
  autoFocus?: boolean;
  id?: string;
}

/** A search field with a button that empties it. */
export default function SearchField({
  value,
  onChange,
  placeholder,
  maxLength,
  autoFocus = false,
  id,
}: SearchFieldProps) {
  const t = useT();
  const field = useRef<HTMLInputElement>(null);
  return (
    <div className="flex h-11 w-full min-w-0 items-center rounded-control border border-line bg-surface ps-3 focus-within:outline-2 focus-within:outline-accent">
      <Icon icon={Search} className="text-faint" />
      <input
        ref={field}
        id={id}
        type="text"
        inputMode="search"
        enterKeyHint="search"
        autoComplete="off"
        value={value}
        maxLength={maxLength}
        autoFocus={autoFocus}
        aria-label={placeholder}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
        data-truncate
        // 16 px: smaller text makes iOS zoom into the field
        className="h-full min-w-0 flex-1 bg-transparent px-2.5 text-[16px] text-ink text-ellipsis outline-none placeholder:text-faint"
      />
      {value ? (
        <button
          type="button"
          aria-label={t('search-clear')}
          onClick={() => {
            onChange('');
            field.current?.focus();
          }}
          className="flex size-10 shrink-0 items-center justify-center text-muted hover:text-ink"
        >
          <Icon icon={X} />
        </button>
      ) : null}
    </div>
  );
}
