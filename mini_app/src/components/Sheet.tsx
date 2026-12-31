import { X } from 'lucide-react';
import { useEffect, useId, useRef, type ReactNode } from 'react';
import { useBackCloses } from '../hooks/useBack';
import { useSwipeDown } from '../hooks/useSwipeDown';
import { useT } from '../i18n/useT';
import IconButton from './IconButton';

interface SheetProps {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}

/**
 * A panel over the page: from the bottom edge of a narrow window, a dialog in
 * the middle of a wider one. A native modal `<dialog>`: the browser keeps the
 * focus inside; closed, it goes back to where it was. Closes on a tap beside it,
 * Esc, "back" and, at the bottom edge, a swipe down.
 */
export default function Sheet({ open, title, onClose, children }: SheetProps) {
  const t = useT();
  const titleId = useId();
  const dialog = useRef<HTMLDialogElement>(null);
  const handle = useRef<HTMLSpanElement>(null);
  useBackCloses(open, onClose);
  useSwipeDown(open, dialog, handle, onClose);

  useEffect(() => {
    const element = dialog.current;
    if (!open || !element) return;
    const opener = document.activeElement;
    element.showModal();
    // the element leaves the page without `close()`, which would do this
    return () => {
      if (opener instanceof HTMLElement) opener.focus({ preventScroll: true });
    };
  }, [open]);

  if (!open) return null;
  return (
    <dialog
      ref={dialog}
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      // a browser may close it without asking, at Esc pressed again and again
      onClose={() => {
        onClose();
        requestAnimationFrame(() => {
          const element = dialog.current;
          // whoever shows it wants it open
          if (element && !element.open) element.showModal();
        });
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
      className="fixed inset-x-0 top-auto bottom-0 m-0 max-h-[85dvh] w-full max-w-none animate-slide-up flex-col overflow-hidden rounded-t-sheet bg-surface text-ink backdrop:bg-scrim open:flex @medium:inset-0 @medium:m-auto @medium:h-fit @medium:max-w-115 @medium:animate-settle @medium:rounded-[18px]"
    >
      <span
        ref={handle}
        aria-hidden
        className="mx-auto mt-2 h-1 w-9 shrink-0 rounded-full bg-surface-3 @medium:hidden"
      />
      <header className="flex shrink-0 items-center justify-between gap-3 ps-4 pe-2 pt-1 @medium:pt-2">
        <h2 id={titleId} className="text-card-title">
          {title}
        </h2>
        <IconButton icon={X} label={t('close')} onClick={onClose} />
      </header>
      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 pt-1 pb-[calc(var(--inset-bottom)+16px)]">
        {children}
      </div>
    </dialog>
  );
}
