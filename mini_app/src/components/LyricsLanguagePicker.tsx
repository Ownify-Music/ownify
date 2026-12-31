import { useSettings } from '../hooks/useUserSettings';
import { useLyricsLanguages } from '../i18n/lyricsLanguages';
import { useT } from '../i18n/useT';
import PickerSheet from './PickerSheet';

/** The language to translate lyrics into; the user's own is marked. */
export default function LyricsLanguagePicker({
  open,
  note,
  onPick,
  onClose,
}: {
  open: boolean;
  /** What the choice will take, above the list. */
  note?: string;
  onPick: (language: string) => void;
  onClose: () => void;
}) {
  const t = useT();
  const settings = useSettings().data;
  return (
    <PickerSheet
      open={open}
      title={t('lyrics-language-title')}
      note={note}
      options={useLyricsLanguages(settings)}
      value={settings?.values.target_language ?? null}
      onPick={onPick}
      onClose={onClose}
    />
  );
}
