import { ChevronDown } from 'lucide-react';
import { useState } from 'react';
import Icon from './Icon';
import PickerSheet from './PickerSheet';
import type { Option } from './Tabs';

interface SelectProps<T extends string> {
  label: string;
  options: Option<T>[];
  value: T;
  onChange: (value: T) => void;
  className?: string;
}

/** A field with the chosen value; a tap opens the list to choose from. */
export default function Select<T extends string>({
  label,
  options,
  value,
  onChange,
  className = '',
}: SelectProps<T>) {
  const [open, setOpen] = useState(false);
  const chosen = options.find((option) => option.value === value);
  return (
    <>
      <button
        type="button"
        role="combobox"
        aria-label={label}
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => setOpen(true)}
        className={`inline-flex h-10 max-w-full min-w-0 items-center justify-between gap-2 rounded-control border border-line bg-surface ps-3 pe-3 text-small font-medium text-ink transition-colors duration-150 hover:bg-surface-2 ${className}`}
      >
        <bdi data-truncate className="truncate">
          {chosen?.label ?? value}
        </bdi>
        <Icon icon={ChevronDown} size={16} className="text-muted" />
      </button>
      <PickerSheet
        open={open}
        title={label}
        options={options}
        value={value}
        onPick={(picked) => {
          const option = options.find((candidate) => candidate.value === picked);
          if (option && option.value !== value) onChange(option.value);
        }}
        onClose={() => setOpen(false)}
      />
    </>
  );
}
