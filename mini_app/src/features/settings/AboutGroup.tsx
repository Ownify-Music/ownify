import { ExternalLink } from 'lucide-react';
import Button from '../../components/Button';
import { InfoRow, SettingsGroup } from '../../components/SettingRow';
import Slot from '../../components/Slot';
import { openExternal } from '../../surroundings/openExternal';
import { useMe } from '../../hooks/useMe';
import { useI18n } from '../../i18n/I18nProvider';
import { useEnabledExtensions } from '../../providers/ExtensionsProvider';

const REPOSITORY = 'https://github.com/Ownify-Music/ownify/blob/main';

export default function AboutGroup() {
  const { t, locale } = useI18n();
  const me = useMe();
  const modules = useEnabledExtensions();
  const changelog = locale === 'ru' ? 'CHANGELOG.ru.md' : 'CHANGELOG.md';
  return (
    <SettingsGroup title={t('settings-group-about')}>
      <InfoRow label={t('about-version')}>
        <span className="text-small text-muted tabular-nums">{me.data?.version ?? '—'}</span>
      </InfoRow>
      <InfoRow label={t('about-modules')}>
        <span className="text-small text-muted">
          {modules.length > 0 ? modules.join(', ') : t('about-no-modules')}
        </span>
      </InfoRow>
      <Slot name="settings.about" />
      <InfoRow label={t('about-changes')}>
        <Button
          size="sm"
          icon={ExternalLink}
          onClick={() => openExternal(`${REPOSITORY}/${changelog}`)}
        >
          {t('about-changes-button')}
        </Button>
      </InfoRow>
    </SettingsGroup>
  );
}
