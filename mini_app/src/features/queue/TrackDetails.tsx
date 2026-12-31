import type { RequestTrack } from '../../api/types';
import { canRetryLyrics } from '../../components/lyricsState';
import RetryLyricsButton from '../../components/RetryLyricsButton';
import { knownValues, soundValues } from '../../components/soundValues';
import { KeyValueGrid } from '../../components/StatGrid';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';

/** The sound of a file as it was measured, and a second try for its lyrics. */
export default function TrackDetails({
  requestId,
  track,
  busy,
}: {
  requestId: string;
  track: RequestTrack;
  busy: boolean;
}) {
  const t = useT();
  const format = useFormat();
  const number = track.track_number;

  const as = soundValues(format);
  const known = knownValues([
    [t('sound-loudness'), as.loudness(track.loudness_lufs)],
    [t('sound-track-gain'), as.gain(track.rg_track_gain)],
    [t('sound-album-gain'), as.gain(track.rg_album_gain)],
    [t('sound-peak'), as.peak(track.rg_track_peak)],
    [t('sound-padding'), as.both(track.enc_delay, track.enc_padding)],
    [t('sound-silence'), as.both(track.leading_silence_ms, track.trailing_silence_ms)],
  ]);

  return (
    <div className="flex flex-col items-start gap-3">
      {known.length > 0 ? (
        <KeyValueGrid items={known} />
      ) : (
        <p className="text-small text-muted">{t('sound-not-analyzed')}</p>
      )}
      {number !== null && canRetryLyrics(track.lyrics_status) ? (
        <RetryLyricsButton requestId={requestId} number={number} disabled={busy} />
      ) : null}
    </div>
  );
}
