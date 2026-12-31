import { describe, expect, it } from 'vitest';
import { describeDevice } from './deviceName';

const CHROME = 'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36';
const SAFARI = 'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Safari/605.1.15';
const MAC = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)';

describe('describeDevice', () => {
  it.each([
    ['Mozilla/5.0 (X11; Linux x86_64; rv:146.0) Gecko/20100101 Firefox/146.0', 'Firefox', 'Linux'],
    [`Mozilla/5.0 (Windows NT 10.0; Win64; x64) ${CHROME}`, 'Chrome', 'Windows'],
    [`Mozilla/5.0 (Windows NT 10.0; Win64; x64) ${CHROME} Edg/143.0`, 'Edge', 'Windows'],
    [`Mozilla/5.0 (X11; Linux x86_64) ${CHROME} YaBrowser/25.12`, 'YaBrowser', 'Linux'],
    [`Mozilla/5.0 (Linux; Android 10; K) ${CHROME}`, 'Chrome', 'Android'],
    [`${MAC} ${SAFARI}`, 'Safari', 'macOS'],
    ['Mozilla/5.0 (iPhone; CPU iPhone OS 26_1) AppleWebKit CriOS/143.0 Safari/604.1', 'Chrome', 'iPhone'],
    ['curl/8', null, null],
  ])('%s', (userAgent, browser, system) => {
    expect(describeDevice(userAgent)).toEqual({ browser, system });
  });

  it('knows an iPad that calls itself a Mac', () => {
    expect(describeDevice(`${MAC} ${SAFARI}`, 5).system).toBe('iPad');
  });

  it('names the program whose window it is', () => {
    const agent = `Mozilla/5.0 (X11; Linux x86_64) ${SAFARI}`;
    expect(describeDevice(agent, 0, 'some-program')).toEqual({
      browser: 'some-program',
      system: 'Linux',
    });
  });
});
