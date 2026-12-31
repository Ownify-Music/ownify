import { Unlink } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useT } from '../i18n/useT';
import Button from './Button';
import FullState from './FullState';

export default function NotFoundPage() {
  const t = useT();
  const navigate = useNavigate();
  return (
    <FullState
      icon={Unlink}
      title={t('not-found-title')}
      hint={t('not-found-hint')}
      action={
        <Button variant="primary" onClick={() => navigate('/')}>
          {t('not-found-home-button')}
        </Button>
      }
    />
  );
}
