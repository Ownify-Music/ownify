import { MicVocal, Trash2 } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { singPath } from '../../api/paths';
import type { TrackFacts, TrackSingalong } from '../../api/types';
import Button from '../../components/Button';
import Card from '../../components/Card';
import Chip from '../../components/Chip';
import ConfirmDialog from '../../components/ConfirmDialog';
import MoreActions, { SheetAction } from '../../components/MoreActions';
import { useErrorText } from '../../i18n/useErrorText';
import { useT } from '../../i18n/useT';
import { useToast } from '../../providers/ToastProvider';
import { useSingRemoval, type SingPart } from './hooks';

const PARTS: SingPart[] = ['words', 'instrumental'];

/** What there is to sing along with, and the way to its page. */
export default function SingCard({
  track,
  offer,
}: {
  track: TrackFacts;
  offer: TrackSingalong;
}) {
  const t = useT();
  const toast = useToast();
  const errorText = useErrorText();
  const navigate = useNavigate();
  const [removing, setRemoving] = useState<SingPart | null>(null);
  const removal = useSingRemoval(track.id, () => {
    toast(t('sing-removed'));
    setRemoving(null);
  });
  const parts = PARTS.filter((part) => offer[part]);
  return (
    <Card className="flex flex-col items-start gap-3.5">
      <div className="flex w-full items-center justify-between gap-2">
        <h2 className="min-w-0 text-section text-ink">{t('sing-title')}</h2>
        {offer.may_remove ? (
          <MoreActions>
            {(close) =>
              parts.map((part) => (
                <SheetAction
                  key={part}
                  title={t(`sing-remove-${part}-button`)}
                  icon={Trash2}
                  onClick={() => {
                    close();
                    setRemoving(part);
                  }}
                />
              ))
            }
          </MoreActions>
        ) : null}
      </div>
      <span className="flex flex-wrap gap-1.5">
        {parts.map((part) => (
          <Chip key={part} tone="ok">
            {t(`sing-chip-${part}`)}
          </Chip>
        ))}
      </span>
      {track.album_id ? (
        <Button
          variant="primary"
          icon={MicVocal}
          onClick={() => navigate(singPath(track.album_id ?? '', track.id))}
        >
          {t('sing-open-button')}
        </Button>
      ) : null}
      <ConfirmDialog
        open={removing !== null}
        title={t(`sing-remove-${removing ?? 'words'}-question`)}
        confirm={t('delete-button')}
        danger
        pending={removal.isPending}
        onConfirm={() =>
          removing &&
          removal.mutate(removing, { onError: (error) => toast(errorText(error)) })
        }
        onClose={() => setRemoving(null)}
      >
        <p className="text-small text-muted">{t('sing-remove-hint')}</p>
      </ConfirmDialog>
    </Card>
  );
}
