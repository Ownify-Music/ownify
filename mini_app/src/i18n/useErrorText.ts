import { ApiError } from '../api/client';
import { problemText } from './problems';
import type { Translate } from './translator';
import { useT } from './useT';

/** What a failed call shows: the server's reason, else the text of its kind. */
export function errorText(t: Translate, error: unknown): string {
  if (!(error instanceof ApiError)) return t('error-unexpected');
  return error.textId ? t(error.textId) : problemText(t, error);
}

export function useErrorText(): (error: unknown) => string {
  const t = useT();
  return (error) => errorText(t, error);
}
