import { Disc3 } from 'lucide-react';
import { useMe } from '../hooks/useMe';
import { useT } from '../i18n/useT';
import { MoreLink } from './Card';
import EmptyState from './EmptyState';
import ScanButton from './ScanButton';
import Slot from './Slot';

/** An empty library and what fills it. */
export default function EmptyLibrary() {
  const t = useT();
  const me = useMe();
  return (
    <EmptyState
      icon={Disc3}
      title={t('library-empty-title')}
      hint={t('library-empty-hint')}
      action={
        <div className="flex flex-col items-center gap-2">
          <div className="flex flex-wrap justify-center gap-2">
            <ScanButton primary />
            <Slot name="library.empty" />
          </div>
          {me.data?.is_admin ? (
            <MoreLink to="/library/import">{t('import-hint')}</MoreLink>
          ) : null}
        </div>
      }
    />
  );
}
