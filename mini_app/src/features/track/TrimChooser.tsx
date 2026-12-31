import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Minus, Play, Plus, Scissors, Square } from 'lucide-react';
import { useState } from 'react';
import { tmaGet, tmaPost } from '../../api/client';
import type {
  TrackFacts,
  TrimOffer,
  TrimResult,
  Waveform as Wave,
} from '../../api/types';
import Button from '../../components/Button';
import ConfirmDialog from '../../components/ConfirmDialog';
import IconButton from '../../components/IconButton';
import QueryError from '../../components/QueryError';
import { Skeleton } from '../../components/Skeleton';
import { useFormat } from '../../i18n/format';
import { useErrorText } from '../../i18n/useErrorText';
import { useT } from '../../i18n/useT';
import { useToast } from '../../providers/ToastProvider';
import { trackQuery } from './hooks';
import {
  cutsSomething,
  firstSpan,
  moveEdge,
  STEP_MS,
  type Edge,
  type Span,
} from './span';
import { useListening } from './useListening';
import Waveform from './Waveform';

/** How much of the end "listen to the end" plays. */
const END_MS = 8000;

interface ChooserProps {
  track: TrackFacts;
  offer: TrimOffer;
  onDone: (result: TrimResult) => void;
  onClose: () => void;
}

/** Chooses the part of a track that stays: by its picture, by steps and by ear. */
export default function TrimChooser(props: ChooserProps) {
  const queryKey = ['waveform', props.track.id];
  const wave = useQuery({
    queryKey,
    queryFn: () => tmaGet<Wave>(`${trackQuery(props.track.id)}/waveform`),
    // of the file as it is now
    staleTime: 0,
    gcTime: 0,
    refetchOnWindowFocus: false,
    retry: false,
  });
  if (wave.isPending) return <Skeleton className="h-44" />;
  if (wave.isError) return <QueryError query={wave} />;
  return <Handles key={wave.data.duration_ms} wave={wave.data} {...props} />;
}

function Handles({ track, offer, wave, onDone, onClose }: ChooserProps & { wave: Wave }) {
  const t = useT();
  const format = useFormat();
  const toast = useToast();
  const errorText = useErrorText();
  const client = useQueryClient();
  const total = wave.duration_ms;
  const [span, setSpan] = useState<Span>(() =>
    firstSpan(total, offer.leading_ms, offer.trailing_ms),
  );
  const [asking, setAsking] = useState(false);
  const listening = useListening(track.id, (error) => toast(errorText(error)));
  const change = (next: Span) => {
    listening.stop();
    setSpan(next);
  };
  const trim = useMutation({
    mutationFn: () =>
      tmaPost<TrimResult>(`${trackQuery(track.id)}/trim`, {
        start_ms: span.start,
        end_ms: span.end,
        duration_ms: total,
      }),
    onSuccess: onDone,
    onError: (error) => {
      toast(errorText(error));
      setAsking(false);
      void client.invalidateQueries({ queryKey: ['waveform', track.id] });
    },
  });

  // tenths of a second: a second is too much for a cut
  const time = (ms: number) => {
    const tenths = Math.round(ms / 100);
    return `${format.duration(Math.floor(tenths / 10) * 1000)}.${tenths % 10}`;
  };
  const stepper = (edge: Edge) => {
    const label = t(edge === 'start' ? 'trim-start' : 'trim-end');
    const step = (by: number) => change(moveEdge(span, edge, span[edge] + by, total));
    return (
      <div className="flex items-center justify-between gap-2">
        <span className="min-w-0 text-small text-muted">{label}</span>
        <span dir="ltr" className="flex items-center">
          <IconButton icon={Minus} label={`${label}: −0.1`} onClick={() => step(-STEP_MS)} />
          <span className="min-w-14 text-center text-small font-medium text-ink tabular-nums">
            {time(span[edge])}
          </span>
          <IconButton icon={Plus} label={`${label}: +0.1`} onClick={() => step(STEP_MS)} />
        </span>
      </div>
    );
  };
  const listen = (name: string, text: string, from: number) => {
    const playing = listening.playing?.name === name;
    return (
      <Button
        size="sm"
        icon={playing ? Square : Play}
        loading={playing && listening.playing?.at === null}
        onClick={() =>
          playing ? listening.stop() : listening.play(name, from, span.end)
        }
      >
        {playing ? t('trim-stop-button') : text}
      </Button>
    );
  };

  return (
    <div className="flex flex-col gap-3">
      <Waveform
        peaks={wave.peaks}
        duration={total}
        span={span}
        at={listening.playing?.at ?? null}
        time={time}
        disabled={trim.isPending}
        onChange={change}
      />
      <div className="flex flex-col @medium:grid @medium:grid-cols-2 @medium:gap-x-6">
        {stepper('start')}
        {stepper('end')}
      </div>
      <p className="text-small font-medium text-ink tabular-nums">
        {t('trim-keep', {
          start: format.duration(span.start),
          end: format.duration(span.end),
          length: format.duration(span.end - span.start),
        })}
      </p>
      <div className="flex flex-wrap gap-2">
        {listen('part', t('trim-listen-button'), span.start)}
        {listen(
          'end',
          t('trim-listen-end-button'),
          Math.max(span.start, span.end - END_MS),
        )}
      </div>
      <div className="flex flex-wrap gap-2 border-t border-line pt-3.5">
        <Button
          variant="primary"
          icon={Scissors}
          disabled={!cutsSomething(span, total)}
          onClick={() => {
            listening.stop();
            setAsking(true);
          }}
        >
          {t('silence-trim-button')}
        </Button>
        <Button onClick={onClose}>{t('cancel-button')}</Button>
      </div>
      <ConfirmDialog
        open={asking}
        title={t('trim-question')}
        confirm={t('silence-trim-button')}
        danger
        pending={trim.isPending}
        onConfirm={() => trim.mutate()}
        onClose={() => setAsking(false)}
      >
        <p className="text-small text-muted">
          {t('trim-question-hint', {
            length: time(total - (span.end - span.start)),
          })}
        </p>
      </ConfirmDialog>
    </div>
  );
}
