import { useMutation } from '@tanstack/react-query';
import { Scissors } from 'lucide-react';
import { useState } from 'react';
import type { TrackFacts, TrimOffer, TrimResult } from '../../api/types';
import Button from '../../components/Button';
import Card from '../../components/Card';
import {
  trimSilence,
  useLeaveSilence,
  useSilenceTexts,
  useTrimRefresh,
} from '../../hooks/useSilence';
import { useFormat } from '../../i18n/format';
import { useErrorText } from '../../i18n/useErrorText';
import { useT } from '../../i18n/useT';
import { useToast } from '../../providers/ToastProvider';
import TrimChooser from './TrimChooser';

/** Cuts long silence off, or everything outside a part chosen by hand. */
export default function TrimCard({ track, offer }: { track: TrackFacts; offer: TrimOffer }) {
  const t = useT();
  const format = useFormat();
  const toast = useToast();
  const errorText = useErrorText();
  const refresh = useTrimRefresh();
  const [choosing, setChoosing] = useState(false);
  const leave = useLeaveSilence((error) => toast(errorText(error)));
  const done = (result: TrimResult) => {
    toast(t('trim-done', { length: format.duration(result.duration_ms) }));
    setChoosing(false);
    refresh();
  };
  const silence = useMutation({
    mutationFn: () => trimSilence(offer.track_id),
    onSuccess: done,
    onError: (error) => {
      toast(errorText(error));
      refresh();
    },
  });
  const silences = useSilenceTexts()(offer);
  const long = offer.leading_ms !== null || offer.trailing_ms !== null;
  const busy = silence.isPending || leave.isPending;

  return (
    <Card className="flex flex-col gap-3.5">
      <h2 className="text-section text-ink">{t('trim-title')}</h2>
      {long ? (
        <div className="text-small text-muted">
          {silences.map((line) => (
            <p key={line}>{line}</p>
          ))}
        </div>
      ) : (
        <p className="text-small text-muted">{t('trim-hint')}</p>
      )}
      {choosing ? (
        <TrimChooser
          track={track}
          offer={offer}
          onDone={done}
          onClose={() => setChoosing(false)}
        />
      ) : (
        <div className="flex flex-wrap gap-2">
          {long ? (
            <>
              <Button
                variant="primary"
                icon={Scissors}
                loading={silence.isPending}
                disabled={busy}
                onClick={() => silence.mutate()}
              >
                {t('trim-silence-button')}
              </Button>
              <Button
                loading={leave.isPending}
                disabled={busy}
                onClick={() => leave.mutate(offer.track_id)}
              >
                {t('silence-leave-button')}
              </Button>
            </>
          ) : null}
          <Button disabled={busy} onClick={() => setChoosing(true)}>
            {t('trim-choose-button')}
          </Button>
        </div>
      )}
    </Card>
  );
}
