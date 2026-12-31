import { useNavigate } from 'react-router-dom';
import { SegmentedControl } from '../../components/Tabs';
import { useMe } from '../../hooks/useMe';
import { useT } from '../../i18n/useT';

const PATHS = {
  active: '/queue',
  everyone: '/queue/everyone',
  history: '/queue/history',
};

/** What runs now, for the user or for everybody, or all the user asked for. */
export default function QueueViews({ view }: { view: keyof typeof PATHS }) {
  const t = useT();
  const navigate = useNavigate();
  const { data: me } = useMe();
  return (
    <SegmentedControl
      label={t('queue-views')}
      options={[
        { value: 'active', label: t('queue-active') },
        ...(me?.several_people || view === 'everyone'
          ? [{ value: 'everyone' as const, label: t('queue-everyone') }]
          : []),
        { value: 'history', label: t('queue-history') },
      ]}
      value={view}
      onChange={(next) => navigate(PATHS[next])}
    />
  );
}
