import { useEffect, useState } from 'react';

const DELAY_MS = 300;

/** The value once it has stopped changing: a search waits for a pause in typing. */
export function useDebounced<T>(value: T): T {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = window.setTimeout(() => setSettled(value), DELAY_MS);
    return () => window.clearTimeout(timer);
  }, [value]);
  return settled;
}
