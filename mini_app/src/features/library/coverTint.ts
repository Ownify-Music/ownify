import { useEffect, useState } from 'react';
import { coverArtUrl } from '../../api/client';

const SIDE = 24;
const COVER_SIZE = 150;

/**
 * The colour a cover leaves in the eye: the average of its pixels, where the
 * saturated ones count more than grey, black and white. `null` when it has no
 * colour of its own.
 */
export function dominantColour(pixels: ArrayLike<number>): string | null {
  const sum = [0, 0, 0];
  let total = 0;
  for (let i = 0; i + 3 < pixels.length; i += 4) {
    const rgb = [pixels[i], pixels[i + 1], pixels[i + 2]];
    const weight = (Math.max(...rgb) - Math.min(...rgb)) ** 2;
    rgb.forEach((value, channel) => {
      sum[channel] += value * weight;
    });
    total += weight;
  }
  if (total === 0) return null;
  const hex = sum.map((value) =>
    Math.round(value / total)
      .toString(16)
      .padStart(2, '0'),
  );
  return `#${hex.join('')}`;
}

/** The colour of a cover of the library; `null` until it is read. */
export function useCoverTint(coverId: string | null | undefined): string | null {
  const [tint, setTint] = useState<string | null>(null);
  useEffect(() => {
    setTint(null);
    if (!coverId) return;
    const image = new Image();
    image.onload = () => {
      const canvas = document.createElement('canvas');
      canvas.width = SIDE;
      canvas.height = SIDE;
      const context = canvas.getContext('2d', { willReadFrequently: true });
      if (!context) return;
      context.drawImage(image, 0, 0, SIDE, SIDE);
      setTint(dominantColour(context.getImageData(0, 0, SIDE, SIDE).data));
    };
    image.src = coverArtUrl(coverId, COVER_SIZE);
    return () => {
      image.onload = null;
    };
  }, [coverId]);
  return tint;
}
