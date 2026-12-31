import { useErrorText } from '../i18n/useErrorText';
import ErrorState from './ErrorState';

/** Why a query has no answer, and the button that asks again. */
export default function QueryError({
  query,
}: {
  query: { error: unknown; refetch: () => unknown };
}) {
  const errorText = useErrorText();
  return (
    <ErrorState message={errorText(query.error)} onRetry={() => void query.refetch()} />
  );
}
