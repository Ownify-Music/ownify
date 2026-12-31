/** What a browser says about itself, in the order it has to be asked. */
const BROWSERS: [RegExp, string][] = [
  [/YaBrowser\//, 'YaBrowser'],
  [/OPR\//, 'Opera'],
  [/Vivaldi\//, 'Vivaldi'],
  [/SamsungBrowser\//, 'Samsung Internet'],
  [/Edg(A|iOS)?\//, 'Edge'],
  [/(Firefox|FxiOS)\//, 'Firefox'],
  // everything built on it says so too
  [/(Chrome|CriOS)\//, 'Chrome'],
  [/Version\/.*Safari\//, 'Safari'],
];

const SYSTEMS: [RegExp, string][] = [
  [/iPhone/, 'iPhone'],
  [/iPad/, 'iPad'],
  [/Android/, 'Android'],
  [/Windows/, 'Windows'],
  [/CrOS/, 'ChromeOS'],
  [/Macintosh/, 'macOS'],
  [/Linux/, 'Linux'],
];

const find = (names: [RegExp, string][], text: string) =>
  names.find(([pattern]) => pattern.test(text))?.[1] ?? null;

/**
 * The browser and the system it runs on, `null` where it does not tell. A
 * program with a window of its own puts its name in the place of the browser.
 */
export function describeDevice(
  userAgent: string,
  touchPoints = 0,
  program?: string,
): { browser: string | null; system: string | null } {
  const system = find(SYSTEMS, userAgent);
  return {
    browser: program ?? find(BROWSERS, userAgent),
    // an iPad calls itself a Mac, but no Mac has a touch screen
    system: system === 'macOS' && touchPoints > 1 ? 'iPad' : system,
  };
}
