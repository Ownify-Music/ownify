import { Lock } from 'lucide-react';
import { useId, type ReactNode } from 'react';
import type {
  EffectiveSettings,
  SettingKey,
  SettingsPatch,
  SettingsValues,
} from '../api/types';
import { useProblemText } from '../i18n/problems';
import { useT } from '../i18n/useT';
import Icon from './Icon';
import RowsCard from './RowsCard';

/** Settings that belong together, as one card of rows. */
export function SettingsGroup({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="flex flex-col gap-2">
      <h2 className="text-section text-ink">{title}</h2>
      <RowsCard>
        {children}
      </RowsCard>
    </section>
  );
}

/** A row of a group that is no setting: a label with a value or a button. */
export function InfoRow({
  label,
  description,
  children,
}: {
  label: ReactNode;
  description?: ReactNode;
  children?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 p-3.5">
      <div className="min-w-0 flex-1 basis-44">
        <p className="text-body font-[560] text-ink">{label}</p>
        {description ? <p className="text-caption text-muted">{description}</p> : null}
      </div>
      {children}
    </div>
  );
}

interface RowProps<V> {
  title: string;
  description?: string;
  setting: SettingKey<V> | SettingKey<V>[];
  settings: EffectiveSettings<V>;
  onReset: (patch: SettingsPatch<V>) => void;
  /** The control; a function gets the id of the title and whether it is locked. */
  children: ReactNode | ((labelId: string, locked: boolean) => ReactNode);
}

/**
 * One setting: its name, what it does, the control and whether it is the
 * server's default. A setting the server locks says why and cannot be changed.
 */
export default function SettingRow<V = SettingsValues>({
  title,
  description,
  setting,
  settings,
  onReset,
  children,
}: RowProps<V>) {
  const t = useT();
  const labelId = useId();
  const problemText = useProblemText();
  const keys = Array.isArray(setting) ? setting : [setting];
  const customized = keys.filter((key) => settings.customized.includes(key));
  const lockedCode = keys.map((key) => settings.locked[key]).find(Boolean);
  const locked = lockedCode !== undefined;
  return (
    <div className="flex flex-col gap-2 p-3.5">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2.5">
        <div className="min-w-0 flex-1 basis-44">
          <h3 id={labelId} className="font-sans text-body font-[560] tracking-normal text-ink">
            {title}
          </h3>
          {description ? <p className="text-caption text-muted">{description}</p> : null}
        </div>
        <fieldset
          disabled={locked}
          aria-labelledby={labelId}
          className="flex min-w-0 max-w-full flex-wrap justify-end disabled:opacity-50"
        >
          {typeof children === 'function' ? children(labelId, locked) : children}
        </fieldset>
      </div>
      {lockedCode ? (
        <p className="flex items-center gap-1.5 text-caption font-medium text-warn">
          <Icon icon={Lock} size={16} />
          {problemText({ code: lockedCode })}
        </p>
      ) : customized.length > 0 ? (
        <button
          type="button"
          className="-my-1.5 min-h-8 self-start text-caption font-medium text-accent"
          onClick={() =>
            onReset(
              Object.fromEntries(customized.map((key) => [key, null])) as SettingsPatch<V>,
            )
          }
        >
          {t('setting-reset-button')}
        </button>
      ) : (
        <p className="text-caption text-faint">{t('setting-default')}</p>
      )}
    </div>
  );
}
