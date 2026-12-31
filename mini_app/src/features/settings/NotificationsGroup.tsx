import type { EffectiveSettings, SettingsPatch } from '../../api/types';
import Select from '../../components/Select';
import SettingRow, { SettingsGroup } from '../../components/SettingRow';
import Slot from '../../components/Slot';
import Switch from '../../components/Switch';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';
import {
  parseQuietHours,
  QUIET_OFF,
  USUAL_NIGHT,
  withHour,
  type QuietHours,
} from './quietHours';

interface Props {
  settings: EffectiveSettings;
  save: (patch: SettingsPatch) => void;
}

const HOURS = Array.from({ length: 24 }, (_, hour) => hour);

/** The kinds of messages the bot writes; each is `[setting, title, hint]`. */
const KINDS = [
  ['notify_lyrics', 'notify-lyrics', 'notify-lyrics-hint'],
  ['notify_scans', 'notify-scans', 'notify-scans-hint'],
  ['weekly_album', 'weekly-title', 'settings-weekly-hint'],
] as const;

/** What the bot writes without being asked, and when it is quiet. */
export default function NotificationsGroup({ settings, save }: Props) {
  const t = useT();
  return (
    <SettingsGroup title={t('settings-group-messages')}>
      {KINDS.map(([setting, title, hint]) => (
        <SettingRow
          key={setting}
          title={t(title)}
          description={t(hint)}
          setting={setting}
          settings={settings}
          onReset={save}
        >
          {(labelId, locked) => (
            <Switch
              labelledBy={labelId}
              checked={settings.values[setting]}
              disabled={locked}
              onChange={(value) => save({ [setting]: value })}
            />
          )}
        </SettingRow>
      ))}
      <Slot name="settings.notifications" />
      <QuietHoursRow settings={settings} save={save} />
    </SettingsGroup>
  );
}

function QuietHoursRow({ settings, save }: Props) {
  const t = useT();
  const hours = parseQuietHours(settings.values.quiet_hours);
  return (
    <SettingRow
      title={t('quiet-title')}
      description={t('quiet-hint')}
      setting="quiet_hours"
      settings={settings}
      onReset={save}
    >
      {(labelId) => (
        <div className="flex flex-wrap items-center justify-end gap-3">
          {hours ? <HourRange hours={hours} save={save} /> : null}
          <Switch
            labelledBy={labelId}
            checked={hours !== null}
            onChange={(on) => save({ quiet_hours: on ? USUAL_NIGHT : QUIET_OFF })}
          />
        </div>
      )}
    </SettingRow>
  );
}

function HourRange({ hours, save }: { hours: QuietHours; save: Props['save'] }) {
  const t = useT();
  const format = useFormat();
  const options = HOURS.map((hour) => ({
    value: String(hour),
    label: format.hour(hour),
  }));
  return (
    <span className="flex items-center gap-2 text-muted">
      <Select
        label={t('quiet-from')}
        options={options}
        value={String(hours.from)}
        onChange={(hour) => save({ quiet_hours: withHour(hours, 'from', Number(hour)) })}
      />
      <span aria-hidden="true">–</span>
      <Select
        label={t('quiet-to')}
        options={options}
        value={String(hours.to)}
        onChange={(hour) => save({ quiet_hours: withHour(hours, 'to', Number(hour)) })}
      />
    </span>
  );
}
