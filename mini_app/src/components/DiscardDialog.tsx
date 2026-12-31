import { useT } from '../i18n/useT';
import ConfirmDialog from './ConfirmDialog';

/** Asks before typed text is given up; goes with `useDraft`. */
export default function DiscardDialog({
  open,
  onDiscard,
  onStay,
}: {
  open: boolean;
  onDiscard: () => void;
  onStay: () => void;
}) {
  const t = useT();
  return (
    <ConfirmDialog
      open={open}
      title={t('discard-title')}
      confirm={t('discard-button')}
      danger
      onConfirm={onDiscard}
      onClose={onStay}
    >
      <p className="text-small text-muted">{t('discard-hint')}</p>
    </ConfirmDialog>
  );
}
