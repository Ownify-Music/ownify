import type { EffectiveSettings, RemoteExtension, RemoteSetting, RemoteValue } from '../../api/types';
import Range from '../../components/Range';
import Select from '../../components/Select';
import SettingRow, { SettingsGroup } from '../../components/SettingRow';
import Switch from '../../components/Switch';
import { useRemoteExtensions, useSaveRemoteSettings } from '../../hooks/useRemoteExtensions';
import { useFormat } from '../../i18n/format';

type Values = Record<string, RemoteValue>;

/** The settings of a container in the form every settings row reads. */
function settingsOf(fields: RemoteSetting[]): EffectiveSettings<Values> {
  const by = (part: 'value' | 'default'): Values =>
    Object.fromEntries(fields.map((field) => [field.key, field[part]]));
  return {
    values: by('value'),
    defaults: by('default'),
    customized: fields.filter((f) => f.value !== f.default).map((f) => f.key),
    locked: {},
    recent_languages: [],
  };
}

function Control({
  field,
  labelId,
  onChange,
}: {
  field: RemoteSetting;
  labelId: string;
  onChange: (value: RemoteValue) => Promise<boolean>;
}) {
  const format = useFormat();
  if (field.type === 'boolean') {
    return (
      <Switch labelledBy={labelId} checked={field.value === true} onChange={onChange} />
    );
  }
  if (field.type === 'select') {
    return (
      <Select
        label={field.label}
        options={field.options}
        value={String(field.value)}
        onChange={onChange}
      />
    );
  }
  return (
    <div className="w-80 max-w-full">
      <Range
        label={field.label}
        labelHidden
        value={Number(field.value)}
        min={field.min ?? 0}
        max={field.max ?? 100}
        step={field.step ?? 1}
        format={format.number}
        onSave={onChange}
      />
    </div>
  );
}

function Group({ extension }: { extension: RemoteExtension }) {
  const save = useSaveRemoteSettings(extension.name);
  const settings = settingsOf(extension.settings);
  return (
    <SettingsGroup title={extension.title}>
      {extension.settings.map((field) => (
        <SettingRow<Values>
          key={field.key}
          title={field.label}
          setting={field.key}
          settings={settings}
          onReset={() => save({ [field.key]: null })}
        >
          {(labelId) => (
            <Control
              field={field}
              labelId={labelId}
              onChange={(value) => save({ [field.key]: value })}
            />
          )}
        </SettingRow>
      ))}
    </SettingsGroup>
  );
}

/** A group per container with settings, drawn from its manifest. */
export default function RemoteGroups() {
  return useRemoteExtensions()
    .filter((extension) => extension.settings.length > 0)
    .map((extension) => <Group key={extension.name} extension={extension} />);
}
