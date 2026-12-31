import { RotateCcw } from 'lucide-react';
import { useState } from 'react';
import { isLyricsEdited, useTrackLyricsRun } from '../hooks/useLyricsActions';
import { useT } from '../i18n/useT';
import Button from './Button';
import ConfirmDialog from './ConfirmDialog';

/**
 * Looks for the lyrics of a track again: for the owner of the request. Lyrics
 * somebody corrected are replaced only after a question.
 */
export default function RetryLyricsButton({
  requestId,
  number,
  disabled = false,
}: {
  requestId: string;
  number: number;
  disabled?: boolean;
}) {
  const t = useT();
  const run = useTrackLyricsRun(requestId);
  const [asking, setAsking] = useState(false);
  return (
    <>
      <Button
        size="sm"
        icon={RotateCcw}
        disabled={disabled}
        loading={run.isPending && !asking}
        onClick={() =>
          run.mutate(
            { number },
            { onError: (error) => setAsking(isLyricsEdited(error)) },
          )
        }
        className="self-start"
      >
        {t('lyrics-retry-button')}
      </Button>
      <ConfirmDialog
        open={asking}
        title={t('lyrics-replace-title')}
        confirm={t('lyrics-replace-button')}
        danger
        pending={run.isPending}
        onConfirm={() =>
          run.mutate({ number, replace: true }, { onSettled: () => setAsking(false) })
        }
        onClose={() => setAsking(false)}
      >
        <p className="text-small text-muted">{t('lyrics-replace-question')}</p>
      </ConfirmDialog>
    </>
  );
}
