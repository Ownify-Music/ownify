import { useMutation } from '@tanstack/react-query';
import { tmaPost } from '../api/client';
import { useErrorText } from '../i18n/useErrorText';
import { useToast } from '../providers/ToastProvider';

/** Ends the session of this browser and forgets everything it has read. */
export function useSignOut() {
  const toast = useToast();
  const errorText = useErrorText();
  return useMutation({
    mutationFn: () => tmaPost('/sign-out', {}),
    onSuccess: () => window.location.replace('/'),
    onError: (error) => toast(errorText(error)),
  });
}
