import { describe, expect, it } from 'vitest';
import { commonFormat, fileFormat } from './fileFormat';

const file = {
  codec: 'flac',
  bit_depth: 24,
  sample_rate: 96_000,
  bitrate_kbps: 2900,
  lossy: false,
};

describe('file formats', () => {
  it('names depth and rate of a lossless file, the bitrate of a lossy one', () => {
    expect(fileFormat(file)).toBe('FLAC 24/96');
    expect(fileFormat({ ...file, bit_depth: 16, sample_rate: 44_100 })).toBe('FLAC 16/44.1');
    expect(fileFormat({ ...file, codec: 'mp3', bitrate_kbps: 320, lossy: true })).toBe(
      'MP3 320',
    );
    expect(fileFormat({ ...file, codec: null })).toBeNull();
  });

  it('finds the format most files share', () => {
    expect(commonFormat(['A', 'B', null, 'B'])).toBe('B');
    expect(commonFormat([null])).toBeNull();
  });
});
