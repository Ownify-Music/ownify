import { glossaryPath } from '../../api/paths';
import type { EffectiveSettings, SettingsPatch } from '../../api/types';
import { MoreLink } from '../../components/Card';
import PickerButton from '../../components/PickerButton';
import SettingRow, { InfoRow, SettingsGroup } from '../../components/SettingRow';
import Switch from '../../components/Switch';
import { SegmentedControl } from '../../components/Tabs';
import { useFormat } from '../../i18n/format';
import { useLyricsLanguages } from '../../i18n/lyricsLanguages';
import { useT } from '../../i18n/useT';

/** What happens to the lyrics of new music. */
export default function LyricsGroup({
  settings,
  save,
}: {
  settings: EffectiveSettings;
  save: (patch: SettingsPatch) => void;
}) {
  const t = useT();
  const format = useFormat();
  const languages = useLyricsLanguages(settings);
  const { values } = settings;
  const row = { settings, onReset: save };
  return (
    <SettingsGroup title={t('settings-group-lyrics')}>
      <SettingRow
        title={t('settings-translate')}
        description={t('settings-translate-hint')}
        setting="translation"
        {...row}
      >
        {(_, locked) => (
          <SegmentedControl
            label={t('settings-translate')}
            options={[
              { value: 'auto', label: t('translate-auto') },
              { value: 'manual', label: t('translate-manual') },
            ]}
            value={values.translation as 'auto' | 'manual'}
            onChange={(translation) => save({ translation })}
            disabled={locked}
          />
        )}
      </SettingRow>
      <SettingRow
        title={t('settings-lyrics-language')}
        description={t('settings-lyrics-language-hint')}
        setting="target_language"
        {...row}
      >
        <PickerButton
          title={t('settings-lyrics-language')}
          options={languages}
          value={values.target_language}
          onPick={(language) => save({ target_language: language })}
        >
          {format.languageName(values.target_language)}
        </PickerButton>
      </SettingRow>
      <SettingRow title={t('settings-lines')} setting="lyrics_mode" {...row}>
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
      <SettingRow
        title={t('settings-romanized')}
        description={t('settings-romanized-hint')}
        setting="cjk_romanize"
        {...row}
      >
        {(labelId, locked) => (
          <Switch
            labelledBy={labelId}
            checked={values.cjk_romanize}
            onChange={(checked) => save({ cjk_romanize: checked })}
            disabled={locked}
          />
        )}
      </SettingRow>
      <InfoRow label={t('glossary-title')} description={t('glossary-about')}>
        <MoreLink to={glossaryPath(null)}>{t('open')}</MoreLink>
      </InfoRow>
    </SettingsGroup>
  );
}
