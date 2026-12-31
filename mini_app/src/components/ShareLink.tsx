import { Copy, Send } from 'lucide-react';
import { useRef } from 'react';
import { shareLink } from '../hooks/shareLink';
import { useT } from '../i18n/useT';
import { useToast } from '../providers/ToastProvider';
import Button from './Button';

/** A link to give somebody: to copy, or to send with Telegram. */
export default function ShareLink({ url, text }: { url: string; text: string }) {
  const t = useT();
  const toast = useToast();
  const box = useRef<HTMLParagraphElement>(null);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(url);
      toast(t('link-copied'));
    } catch {
      // not allowed here: select it, so the user can copy it
      if (box.current) window.getSelection()?.selectAllChildren(box.current);
    }
  };

  return (
    <div className="flex flex-col gap-3">
      <p
        ref={box}
        dir="ltr"
        className="rounded-control border border-line bg-surface-2 px-3 py-2.5 text-small break-all text-ink select-all"
      >
        {url}
      </p>
      <div className="flex flex-wrap gap-2 *:flex-1">
        <Button icon={Copy} onClick={() => void copy()}>
          {t('link-copy-button')}
        </Button>
        <Button icon={Send} variant="primary" onClick={() => shareLink(url, text)}>
          {t('share-button')}
        </Button>
      </div>
    </div>
  );
}
