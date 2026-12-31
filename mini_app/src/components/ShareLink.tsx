import { Copy, Send } from 'lucide-react';
import { useRef } from 'react';
import { useT } from '../i18n/useT';
import { useCopy } from '../hooks/useCopy';
import { shareUrl } from '../surroundings/shareUrl';
import Button from './Button';

/** A link to give somebody: to copy, or to send with Telegram. */
export default function ShareLink({ url, text }: { url: string; text: string }) {
  const t = useT();
  const box = useRef<HTMLParagraphElement>(null);
  const copy = useCopy(box);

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
        <Button icon={Copy} onClick={() => void copy(url, t('link-copied'))}>
          {t('link-copy-button')}
        </Button>
        <Button icon={Send} variant="primary" onClick={() => shareUrl(url, text)}>
          {t('share-button')}
        </Button>
      </div>
    </div>
  );
}
