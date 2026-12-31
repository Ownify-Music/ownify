import { useNavigate } from 'react-router-dom';
import { SegmentedControl } from '../../components/Tabs';
import { useT } from '../../i18n/useT';

/** Albums or artists: two pages of one library. */
export default function LibraryViews({ view }: { view: 'albums' | 'artists' }) {
  const t = useT();
  const navigate = useNavigate();
  return (
    <SegmentedControl
      label={t('library-views')}
      options={[
        { value: 'albums', label: t('library-albums') },
        { value: 'artists', label: t('library-artists') },
      ]}
      value={view}
      onChange={(next) => navigate(next === 'albums' ? '/library' : '/library/artists')}
    />
  );
}
