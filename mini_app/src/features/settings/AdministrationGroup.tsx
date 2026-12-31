import { MoreLink } from '../../components/Card';
import { InfoRow, SettingsGroup } from '../../components/SettingRow';
import { useMe } from '../../hooks/useMe';
import { useT } from '../../i18n/useT';

/** What concerns everybody on the server; only administrators see it. */
export default function AdministrationGroup() {
  const t = useT();
  const me = useMe();
  if (!me.data?.is_admin) return null;
  return (
    <SettingsGroup title={t('settings-group-administration')}>
      <InfoRow label={t('import-title')} description={t('import-hint')}>
        <MoreLink to="/library/import">{t('open')}</MoreLink>
      </InfoRow>
      <InfoRow label={t('people-title')} description={t('people-hint')}>
        <MoreLink to="/settings/people">{t('open')}</MoreLink>
      </InfoRow>
      <InfoRow label={t('server-settings-title')} description={t('server-settings-hint')}>
        <MoreLink to="/settings/server">{t('open')}</MoreLink>
      </InfoRow>
      <InfoRow label={t('checks-title')}>
        <MoreLink to="/doctor">{t('open')}</MoreLink>
      </InfoRow>
    </SettingsGroup>
  );
}
