import type { ReactNode } from 'react';
import { useT } from '../i18n/useT';
import Button from './Button';
import Sheet from './Sheet';

const NAMES_SHOWN = 5;

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  /** What is affected: the first five by name, then how many more. */
  names?: string[];
  /** What follows from it. */
  children?: ReactNode;
  confirm: string;
  /** It destroys something. */
  danger?: boolean;
  /** It cannot be done, or not yet. */
  disabled?: boolean;
  /** It is being done: the question stays until the answer. */
  pending?: boolean;
  onConfirm: () => void;
  onClose: () => void;
}

/** Asks before something that cannot be undone or that costs something. */
export default function ConfirmDialog({
  open,
  title,
  names = [],
  children,
  confirm,
  danger = false,
  disabled = false,
  pending = false,
  onConfirm,
  onClose,
}: ConfirmDialogProps) {
  const t = useT();
  const more = names.length - NAMES_SHOWN;
  const close = () => {
    if (!pending) onClose();
  };
  return (
    <Sheet open={open} title={title} onClose={close}>
      <div className="flex flex-col gap-3">
        {names.length > 0 ? (
          <ul className="flex flex-col gap-1 text-body font-[560] text-ink">
            {names.slice(0, NAMES_SHOWN).map((name, index) => (
              <li key={index} className="break-words">
                <bdi>{name}</bdi>
              </li>
            ))}
            {more > 0 ? (
              <li className="text-small font-normal text-muted">
                {t('names-more', { count: more })}
              </li>
            ) : null}
          </ul>
        ) : null}
        {children}
        <div className="grid grid-cols-2 gap-2 pt-1">
          <Button onClick={close}>{t('cancel-button')}</Button>
          <Button
            variant={danger ? 'danger' : 'primary'}
            disabled={disabled}
            loading={pending}
            onClick={onConfirm}
          >
            {confirm}
          </Button>
        </div>
      </div>
    </Sheet>
  );
}
