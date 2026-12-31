import type {
  EffectiveSettings,
  ServerSettingsValues,
  SettingsPatch,
} from '../../api/types';
import Page from '../../components/Page';
import PickerButton from '../../components/PickerButton';
import QueryError from '../../components/QueryError';
import SettingRow, { SettingsGroup } from '../../components/SettingRow';
import { RowsSkeleton } from '../../components/Skeleton';
import Slot from '../../components/Slot';
import Switch from '../../components/Switch';
import { SegmentedControl } from '../../components/Tabs';
import { useSaveServerSettings, useServerSettings } from '../../hooks/useServerSettings';
import { LANGUAGES } from '../../i18n/catalogs';
import { useFormat } from '../../i18n/format';
import { useLyricsLanguages } from '../../i18n/lyricsLanguages';
import { useT } from '../../i18n/useT';
import LimitSelect, { BUDGET, LIMIT_NAMES, LIMIT_TEXTS } from './LimitSelect';

const AS_INTERFACE = 'interface';

interface GroupProps {
  settings: EffectiveSettings<ServerSettingsValues>;
  save: (patch: SettingsPatch<ServerSettingsValues>) => void;
}

/** What an administrator changes for everybody on the server. */
export default function ServerSettingsPage() {
  const t = useT();
  const settings = useServerSettings();
  const save = useSaveServerSettings();
  return (
    <Page title={t('server-settings-title')} width="text">
      <p className="text-body text-muted">{t('server-settings-hint')}</p>
      {settings.isPending ? (
        <RowsSkeleton rows={4} />
      ) : settings.isError ? (
        <QueryError query={settings} />
      ) : (
        <>
          <TranslationGroup settings={settings.data} save={save} />
          <DefaultsGroup settings={settings.data} save={save} />
          <LimitsGroup settings={settings.data} save={save} />
          <Slot name="settings.server" />
        </>
      )}
    </Page>
  );
}

function TranslationGroup({ settings, save }: GroupProps) {
  const t = useT();
  return (
    <SettingsGroup title={t('settings-group-lyrics')}>
      <SettingRow<ServerSettingsValues>
        title={t('settings-translate')}
        description={t('server-translate-hint')}
        setting="lyrics_translation_enabled"
        settings={settings}
        onReset={save}
      >
        {(labelId) => (
          <Switch
            labelledBy={labelId}
            checked={settings.values.lyrics_translation_enabled}
            onChange={(checked) => save({ lyrics_translation_enabled: checked })}
          />
        )}
      </SettingRow>
    </SettingsGroup>
  );
}

/** The values of those who chose nothing themselves. */
function DefaultsGroup({ settings, save }: GroupProps) {
  const t = useT();
  const { values } = settings;
  const row = { settings, onReset: save };
  return (
    <SettingsGroup title={t('server-group-defaults')}>
      <LyricsLanguageRow settings={settings} save={save} />
      <SettingRow<ServerSettingsValues>
        title={t('settings-lines')}
        setting="lyrics_mode"
        {...row}
      >
        <SegmentedControl
          label={t('settings-lines')}
          options={[
            { value: 'translated', label: t('lines-translated') },
            { value: 'bilingual', label: t('lines-bilingual') },
          ]}
          value={values.lyrics_mode}
          onChange={(mode) => save({ lyrics_mode: mode })}
        />
      </SettingRow>
      <SettingRow<ServerSettingsValues>
        title={t('settings-romanized')}
        description={t('settings-romanized-hint')}
        setting="lyrics_cjk_romanize"
        {...row}
      >
        {(labelId) => (
          <Switch
            labelledBy={labelId}
            checked={values.lyrics_cjk_romanize}
            onChange={(checked) => save({ lyrics_cjk_romanize: checked })}
          />
        )}
      </SettingRow>
      <InterfaceLanguageRow settings={settings} save={save} />
    </SettingsGroup>
  );
}

/** What one person may use, unless they are an administrator, and all of them. */
function LimitsGroup({ settings, save }: GroupProps) {
  const t = useT();
  const limits = [
    ...LIMIT_NAMES.map((limit) => ({ limit, setting: `user_max_${limit}` as const })),
    { limit: BUDGET, setting: BUDGET } as const,
  ];
  return (
    <SettingsGroup title={t('server-group-limits')}>
      {limits.map(({ limit, setting }) => {
        const { title, hint } = LIMIT_TEXTS[limit];
        return (
          <SettingRow<ServerSettingsValues>
            key={limit}
            title={t(title)}
            description={hint ? t(hint) : undefined}
            setting={setting}
            settings={settings}
            onReset={save}
          >
            <LimitSelect
              name={limit}
              value={settings.values[setting]}
              onChange={(value) => save({ [setting]: value })}
            />
          </SettingRow>
        );
      })}
    </SettingsGroup>
  );
}

function LyricsLanguageRow({ settings, save }: GroupProps) {
  const t = useT();
  const format = useFormat();
  const languages = useLyricsLanguages(undefined);
  const language = settings.values.lyrics_target_language;
  const asInterface = { value: AS_INTERFACE, label: t('server-as-interface') };
  return (
    <SettingRow<ServerSettingsValues>
      title={t('settings-lyrics-language')}
      setting="lyrics_target_language"
      settings={settings}
      onReset={save}
    >
      <PickerButton
        title={t('settings-lyrics-language')}
        options={[asInterface, ...languages]}
        value={language || AS_INTERFACE}
        onPick={(value) =>
          save({ lyrics_target_language: value === AS_INTERFACE ? '' : value })
        }
      >
        {language ? format.languageName(language) : asInterface.label}
      </PickerButton>
    </SettingRow>
  );
}

function InterfaceLanguageRow({ settings, save }: GroupProps) {
  const t = useT();
  const format = useFormat();
  const locale = settings.values.interface_default_language;
  return (
    <SettingRow<ServerSettingsValues>
      title={t('settings-interface-language')}
      description={t('server-interface-language-hint')}
      setting="interface_default_language"
      settings={settings}
      onReset={save}
    >
      <PickerButton
        title={t('settings-interface-language')}
        options={LANGUAGES.map((item) => ({
          value: item.locale,
          label: item.name,
          keywords: format.languageName(item.locale),
        }))}
        value={locale}
        onPick={(value) => save({ interface_default_language: value })}
      >
        <bdi>{LANGUAGES.find((item) => item.locale === locale)?.name ?? locale}</bdi>
      </PickerButton>
    </SettingRow>
  );
}
