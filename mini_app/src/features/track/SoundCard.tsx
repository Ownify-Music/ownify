import type { TrackSound } from '../../api/types';
import Card from '../../components/Card';
import Chip from '../../components/Chip';
import { knownValues, soundValues } from '../../components/soundValues';
import { KeyValueGrid } from '../../components/StatGrid';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';
import GainLadder, { type Gain } from './GainLadder';

const TONES = { analyzed: 'ok', pending: 'info', unknown: 'idle' } as const;
/** A peak above this is cut off by a player without ReplayGain. */
const FULL_SCALE = 1;

/** The sound of the file as it was measured: nothing here changes it. */
export default function SoundCard({ sound }: { sound: TrackSound }) {
  const t = useT();
  const format = useFormat();
  const as = soundValues(format);
  const values = knownValues([
    [t('sound-loudness'), as.loudness(sound.loudness_lufs)],
    [t('sound-range'), as.range(sound.loudness_range_lu)],
    [
      t('sound-bit-depth'),
      sound.bit_depth && t('sound-bits', { value: sound.bit_depth }),
    ],
    [
      t('sound-sample-rate'),
      sound.sample_rate &&
        t('sound-khz', {
          value: format.decimal(
            sound.sample_rate / 1000,
            sound.sample_rate % 1000 === 0 ? 0 : 1,
          ),
        }),
    ],
    [
      t('sound-bitrate'),
      sound.bitrate_kbps &&
        t('sound-kbps', { value: format.number(sound.bitrate_kbps) }),
    ],
    [t('sound-padding'), as.both(sound.enc_delay, sound.enc_padding)],
    [t('sound-silence'), as.both(sound.leading_silence_ms, sound.trailing_silence_ms)],
  ].map(([label, value]) => [String(label), value ? String(value) : null]));

  const step = (label: string, gain: number | null, peak: number | null): Gain[] =>
    gain === null
      ? []
      : [
          {
            label,
            gain,
            text: as.gain(gain) ?? '',
            peak:
              peak === null
                ? null
                : {
                    label: t('sound-peak'),
                    text: as.peak(peak) ?? '',
                    over: peak > FULL_SCALE,
                  },
          },
        ];
  const gains = [
    ...step(t('sound-track-gain'), sound.track_gain, sound.track_peak),
    ...step(t('sound-album-gain'), sound.album_gain, sound.album_peak),
  ];

  return (
    <Card className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-section text-ink">{t('track-sound-title')}</h2>
        <div className="flex flex-wrap gap-1.5">
          {sound.gapless ? <Chip>{t('album-gapless')}</Chip> : null}
          <Chip tone={TONES[sound.state]}>{t(`track-sound-${sound.state}`)}</Chip>
        </div>
      </div>
      {sound.state === 'analyzed' ? null : (
        <p className="text-small text-muted">{t(`track-sound-${sound.state}-hint`)}</p>
      )}
      {values.length > 0 ? <KeyValueGrid items={values} /> : null}
      {gains.length > 0 ? (
        <div className="flex flex-col gap-3 border-t border-line pt-3.5">
          <GainLadder gains={gains} />
          <p className="text-caption text-muted">{t('track-gain-hint')}</p>
        </div>
      ) : null}
    </Card>
  );
}
