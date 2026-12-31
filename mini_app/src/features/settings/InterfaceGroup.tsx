import type { EffectiveSettings, SettingsPatch, Theme } from '../../api/types';
import Button from '../../components/Button';
import { MoreLink } from '../../components/Card';
import PickerButton from '../../components/PickerButton';
import type { PickerOption } from '../../components/PickerSheet';
import SettingRow, { InfoRow, SettingsGroup } from '../../components/SettingRow';
import { SegmentedControl } from '../../components/Tabs';
import { useSignOut } from '../../hooks/useSignOut';
import { LANGUAGES } from '../../i18n/catalogs';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';
import { useSurroundings } from '../../providers/SurroundingsProvider';

const THEMES: Theme[] = ['system', 'light', 'dark'];
const AS_IN_TELEGRAM = 'telegram';

/** How the app itself looks and speaks. */
export default function InterfaceGroup({
  settings,
  save,
}: {
  settings: EffectiveSettings;
  save: (patch: SettingsPatch) => void;
}) {
  const t = useT();
  const format = useFormat();
  const { kind } = useSurroundings();
  const signOut = useSignOut();
  const { interface_language: locale, theme } = settings.values;
  const chosen = settings.customized.includes('interface_language');
  const options: PickerOption[] = [
    { value: AS_IN_TELEGRAM, label: t('settings-as-in-telegram') },
    ...LANGUAGES.map((language) => ({
      value: language.locale,
      label: language.name,
      caption: language.reviewed ? undefined : t('settings-machine-translated'),
      keywords: format.languageName(language.locale),
    })),
  ];
  return (
    <SettingsGroup title={t('settings-group-interface')}>
      <SettingRow
        title={t('settings-interface-language')}
        description={t('settings-interface-language-hint')}
        setting="interface_language"
        settings={settings}
        onReset={save}
      >
        <PickerButton
          title={t('settings-interface-language')}
          options={options}
          value={chosen ? locale : AS_IN_TELEGRAM}
          onPick={(value) =>
            save({ interface_language: value === AS_IN_TELEGRAM ? null : value })
          }
        >
          <bdi>{LANGUAGES.find((language) => language.locale === locale)?.name ?? locale}</bdi>
        </PickerButton>
      </SettingRow>
      <SettingRow
        title={t('settings-look')}
        setting="theme"
        settings={settings}
        onReset={save}
      >
        <SegmentedControl
          label={t('settings-look')}
          options={THEMES.map((value) => ({ value, label: t(`theme-${value}`) }))}
          value={theme}
          onChange={(value) => save({ theme: value })}
        />
      </SettingRow>
      <InfoRow label={t('devices-title')} description={t('devices-hint')}>
        <MoreLink to="/settings/devices">{t('open')}</MoreLink>
      </InfoRow>
      {kind === 'browser' ? (
        <InfoRow label={t('device-this-chip')}>
          <Button size="sm" loading={signOut.isPending} onClick={() => signOut.mutate()}>
            {t('device-end-button')}
          </Button>
        </InfoRow>
      ) : null}
    </SettingsGroup>
  );
}
