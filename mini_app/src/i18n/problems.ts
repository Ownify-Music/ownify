import { MODULES } from './catalogs';
import type { TextArgs, Translate } from './translator';
import { useT } from './useT';

/** The backend's reason: a stable code, what its text needs, English for logs. */
export interface ProblemReason {
  code: string | null;
  params?: Record<string, unknown> | null;
  detail?: string | null;
}

/**
 * Why something was refused or failed: `problem-<code>` of the core's texts or
 * `<module>-problem-<code>` of a module's. The English `detail` shows only
 * when there is no text for the code; answers of older versions have no code.
 */
export function problemText(
  t: Translate,
  { code, params, detail }: ProblemReason,
): string {
  if (!code) return detail || t('error-unexpected');
  const id = [
    `problem-${code}`,
    ...MODULES.map((name) => `${name}-problem-${code}`),
  ].find((candidate) => t.has(candidate));
  return id
    ? t(id, (params ?? {}) as TextArgs)
    : t('problem-unknown', { detail: detail || code });
}

export function useProblemText(): (reason: ProblemReason) => string {
  const t = useT();
  return (reason) => problemText(t, reason);
}
