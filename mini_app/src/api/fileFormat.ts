/** "FLAC 24/96" / "Opus 124" of one track file; null when unknown. */
export function fileFormat(track: {
  codec: string | null;
  bit_depth: number | null;
  sample_rate: number | null;
  bitrate_kbps: number | null;
  lossy: boolean;
}): string | null {
  if (!track.codec) return null;
  const codec = track.codec.toUpperCase();
  if (!track.lossy && track.bit_depth && track.sample_rate) {
    const khz = track.sample_rate / 1000;
    return `${codec} ${track.bit_depth}/${Number.isInteger(khz) ? khz : khz.toFixed(1)}`;
  }
  return track.bitrate_kbps ? `${codec} ${track.bitrate_kbps}` : codec;
}

/** The format most files share; a file in another one shows its own. */
export function commonFormat(formats: (string | null)[]): string | null {
  const counts = new Map<string, number>();
  for (const format of formats) {
    if (format) counts.set(format, (counts.get(format) ?? 0) + 1);
  }
  let best: string | null = null;
  for (const [format, count] of counts) {
    if (best === null || count > (counts.get(best) ?? 0)) best = format;
  }
  return best;
}
