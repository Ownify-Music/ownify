import { useErrorText } from '../i18n/useErrorText';
import { useToast } from '../providers/ToastProvider';

/**
 * Sends a change and hands the answer to `onSaved`; a refusal is told in a
 * toast. Answers whether it was saved.
 */
export function useSave<Change, Answer>(
  send: (change: Change) => Promise<Answer>,
  onSaved: (answer: Answer) => void,
): (change: Change) => Promise<boolean> {
  const toast = useToast();
  const errorText = useErrorText();
  return async (change) => {
    try {
      onSaved(await send(change));
      return true;
    } catch (error) {
      toast(errorText(error));
      return false;
    }
  };
}
