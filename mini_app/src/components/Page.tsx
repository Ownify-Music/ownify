import { ChevronLeft } from 'lucide-react';
import type { ReactNode } from 'react';
import { useBackLink } from '../hooks/useBack';
import { useT } from '../i18n/useT';
import { DirectionalIcon } from './Icon';

/** The back link of a page outside Telegram, which draws its own button. */
export function BackLink() {
  const t = useT();
  const goBack = useBackLink();
  if (!goBack) return null;
  return (
    <button
      type="button"
      onClick={goBack}
      className="-ms-1.5 flex h-8 items-center gap-0.5 self-start rounded-small pe-2 text-small font-medium text-muted hover:text-ink"
    >
      <DirectionalIcon icon={ChevronLeft} />
      {t('nav-back')}
    </button>
  );
}

interface PageProps {
  /** Without a title the page draws its own header. */
  title?: string;
  /** Buttons at the end of the title's row. */
  actions?: ReactNode;
  /** `text`: pages that are read or filled in, not browsed. */
  width?: 'content' | 'text';
  /** Stands beside its list in a wide window: no back link there. */
  pane?: boolean;
  children: ReactNode;
}

/** The frame of every page: its margins, widest size, back link and title. */
export default function Page({
  title,
  actions,
  width = 'content',
  pane = false,
  children,
}: PageProps) {
  return (
    <div
      className={`mx-auto flex w-full flex-col gap-4.5 px-4 pt-4 pb-6 @medium:px-7 @medium:py-6 @expanded:px-9 @expanded:py-7 ${
        width === 'text' ? 'max-w-190' : 'max-w-295'
      }`}
    >
      {pane ? (
        <div className="contents @split:hidden">
          <BackLink />
        </div>
      ) : (
        <BackLink />
      )}
      {title ? (
        <header className="flex min-h-10 flex-wrap items-center justify-between gap-x-3 gap-y-2">
          <h1 className="min-w-0 text-title text-balance break-words text-ink">{title}</h1>
          {actions ? <div className="flex items-center gap-2">{actions}</div> : null}
        </header>
      ) : null}
      {children}
    </div>
  );
}
