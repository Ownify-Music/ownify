import { Ellipsis, type LucideIcon } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import { useT } from '../i18n/useT';
import Button from './Button';
import IconButton from './IconButton';
import Sheet from './Sheet';

/** The further actions of a page, behind "..."; `children` get what closes them. */
export default function MoreActions({
  children,
}: {
  children: (close: () => void) => ReactNode;
}) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);
  return (
    <>
      <IconButton
        icon={Ellipsis}
        label={t('more-actions')}
        onClick={() => setOpen(true)}
      />
      <Sheet open={open} title={t('more-actions')} onClose={close}>
        <div className="flex flex-col gap-3 pb-1">{children(close)}</div>
      </Sheet>
    </>
  );
}

/** One of them: a button with a sentence about it. */
export function SheetAction({
  title,
  hint,
  ...button
}: {
  title: string;
  hint?: string;
  icon: LucideIcon;
  variant?: 'secondary' | 'danger';
  disabled?: boolean;
  onClick: () => void;
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <Button {...button} className="w-full">
        {title}
      </Button>
      {hint ? <p className="text-caption text-muted">{hint}</p> : null}
    </div>
  );
}
