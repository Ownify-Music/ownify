import { describe, expect, it } from 'vitest';
import css from './styles.css?raw';

type Rgb = [number, number, number];

/** The custom properties of one `selector { … }` block. */
function tokensOf(selector: string): Record<string, string> {
  const start = css.indexOf(`${selector} {`);
  const block = css.slice(start, css.indexOf('}', start));
  return Object.fromEntries(
    [...block.matchAll(/--([\w-]+):\s*([^;]+);/g)].map(([, name, value]) => [name, value]),
  );
}

const LIGHT = tokensOf(':root');
const DARK = { ...LIGHT, ...tokensOf(":root[data-theme='dark']") };

/** A colour as it looks painted over `below`. */
function paint(value: string, below: Rgb = [0, 0, 0]): Rgb {
  const hex = /^#([0-9a-f]{6})$/.exec(value)?.[1];
  if (hex) {
    return [0, 2, 4].map((at) => parseInt(hex.slice(at, at + 2), 16)) as Rgb;
  }
  const parts = /^rgba\(([\d., ]+)\)$/.exec(value)?.[1].split(',').map(Number);
  if (parts?.length !== 4) throw new Error(`not a colour: ${value}`);
  const alpha = parts[3];
  return below.map((channel, i) => parts[i] * alpha + channel * (1 - alpha)) as Rgb;
}

function luminance(color: Rgb): number {
  const [r, g, b] = color.map((channel) => {
    const value = channel / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(text: Rgb, background: Rgb): number {
  const [light, dark] = [luminance(text), luminance(background)].sort((a, b) => b - a);
  return (light + 0.05) / (dark + 0.05);
}

const AA = 4.5;
const TEXTS = ['ink', 'muted', 'faint', 'accent'];
const TONES = ['accent', 'ok', 'warn', 'bad', 'info', 'idle'];

describe.each([
  ['light', LIGHT],
  ['dark', DARK],
])('the %s theme', (_, tokens) => {
  it.each(TEXTS)('has a readable %s on the page and on cards', (name) => {
    for (const background of ['bg', 'surface']) {
      expect(contrast(paint(tokens[name]), paint(tokens[background]))).toBeGreaterThanOrEqual(
        AA,
      );
    }
  });

  it.each(TONES)('has a readable %s on its soft background', (name) => {
    for (const below of ['bg', 'surface']) {
      const soft = paint(tokens[`${name}-soft`], paint(tokens[below]));
      expect(contrast(paint(tokens[name]), soft)).toBeGreaterThanOrEqual(AA);
    }
  });

  it.each(['accent', 'bad'])('has a readable label on a %s button', (name) => {
    expect(
      contrast(paint(tokens[`${name}-ink`]), paint(tokens[name])),
    ).toBeGreaterThanOrEqual(AA);
  });

  it('has quiet text readable on chips', () => {
    expect(contrast(paint(tokens.muted), paint(tokens['surface-2']))).toBeGreaterThanOrEqual(
      AA,
    );
  });
});

it('the dark theme sets every colour of the light one', () => {
  expect(Object.keys(tokensOf(":root[data-theme='dark']")).sort()).toEqual(
    Object.keys(LIGHT).sort(),
  );
});
