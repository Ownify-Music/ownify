import { useT } from '../i18n/useT';
import Sheet from './Sheet';
import ShareLink from './ShareLink';

/** The link to an album or a request, to copy or to send with Telegram. */
export default function ShareSheet({
  link,
  title,
  open,
  onClose,
}: {
  link: string;
  title: string;
  open: boolean;
  onClose: () => void;
}) {
  const t = useT();
  return (
    <Sheet open={open} title={t('share-title')} onClose={onClose}>
      <div className="flex flex-col gap-3 pb-1 text-start">
        <p className="text-small text-muted">{t('share-hint')}</p>
        <ShareLink url={link} text={title} />
      </div>
    </Sheet>
  );
}
