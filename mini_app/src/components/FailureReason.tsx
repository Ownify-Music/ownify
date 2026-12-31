import { useProblemText } from '../i18n/problems';

interface Failure {
  error_code: string | null;
  error_params: Record<string, unknown> | null;
  error: string | null;
}

/** Why a request failed, in two lines at most; nothing when it did not. */
export default function FailureReason({ of }: { of: Failure }) {
  const problemText = useProblemText();
  if (!of.error_code && !of.error) return null;
  return (
    <p className="line-clamp-2 text-caption text-muted" data-truncate>
      {problemText({ code: of.error_code, params: of.error_params, detail: of.error })}
    </p>
  );
}
