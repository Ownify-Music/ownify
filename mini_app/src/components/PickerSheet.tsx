import { Check } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { useT } from '../i18n/useT';
import Icon from './Icon';
import SearchField from './SearchField';
import Sheet from './Sheet';

export interface PickerOption {
  value: string;
  label: string;
  /** A second line: "machine-translated". */
  caption?: string;
  /** Other words the option is found by. */
  keywords?: string;
}

interface PickerSheetProps {
  open: boolean;
  title: string;
  /** What the choice will take or change, above the list. */
  note?: string;
  options: PickerOption[];
  value: string | null;
  onPick: (value: string) => void;
  onClose: () => void;
}

/** A list this short is seen whole: nothing to search for. */
const SHORT_LIST = 8;

function matches(option: PickerOption, words: string): boolean {
  const wanted = words.trim().toLocaleLowerCase();
  return `${option.label} ${option.keywords ?? ''} ${option.value}`
    .toLocaleLowerCase()
    .includes(wanted);
}

/** A list to choose one value from; a long one has a search field. */
export default function PickerSheet({
  open,
  title,
  note,
  options,
  value,
  onPick,
  onClose,
}: PickerSheetProps) {
  const t = useT();
  const [words, setWords] = useState('');
  useEffect(() => {
    if (!open) setWords('');
  }, [open]);
  const current = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (open) current.current?.scrollIntoView({ block: 'center' });
  }, [open]);
  const shown = options.filter((option) => matches(option, words));
  return (
    <Sheet open={open} title={title} onClose={onClose}>
      {options.length > SHORT_LIST ? (
        <div className="sticky top-0 z-10 flex bg-surface pb-2">
          <SearchField
            value={words}
            onChange={setWords}
            placeholder={t('picker-search')}
          />
        </div>
      ) : null}
      {note ? <p className="px-3 pb-2 text-caption text-muted">{note}</p> : null}
      <ul className="flex flex-col gap-0.5">
        {shown.map((option) => {
          const chosen = option.value === value;
          return (
            <li key={option.value}>
              <button
                ref={chosen ? current : undefined}
                type="button"
                aria-pressed={chosen}
                onClick={() => {
                  onPick(option.value);
                  onClose();
                }}
                className={`flex min-h-11 w-full items-center gap-3 rounded-control px-3 py-1.5 text-start ${
                  chosen ? 'bg-accent-soft' : 'hover:bg-surface-2'
                }`}
              >
                <span className="min-w-0 flex-1">
                  <bdi className="block text-body font-medium text-ink">{option.label}</bdi>
                  {option.caption ? (
                    <span className="block text-caption text-muted">{option.caption}</span>
                  ) : null}
                </span>
                {chosen ? <Icon icon={Check} className="text-accent" /> : null}
              </button>
            </li>
          );
        })}
      </ul>
      {shown.length === 0 ? (
        <p className="py-6 text-center text-small text-muted">{t('picker-nothing')}</p>
      ) : null}
    </Sheet>
  );
}
