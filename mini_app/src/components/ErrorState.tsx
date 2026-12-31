import { CloudAlert } from 'lucide-react';
import { useT } from '../i18n/useT';
import Button from './Button';
import EmptyState from './EmptyState';

interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
}

export default function ErrorState({ message, onRetry }: ErrorStateProps) {
  const t = useT();
  return (
    <EmptyState
      icon={CloudAlert}
      title={message}
      action={onRetry ? <Button onClick={onRetry}>{t('retry')}</Button> : null}
    />
  );
}
