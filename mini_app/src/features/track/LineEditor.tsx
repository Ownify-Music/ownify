import type { KeyboardEvent } from 'react';
import type { LyricsLine } from '../../api/types';
import Button from '../../components/Button';
import TextField from '../../components/TextField';
import { useT } from '../../i18n/useT';

const MAX_TEXT = 500;

export interface LineDraft {
  /** The line it was opened on; one sung twice is in the list twice. */
  index: number;
  time_ms: number | null;
  text: string;
  translation: string;
  /** Of the lyrics the draft was made from. */
  version: string;
  /** Somebody else was faster: the line as it is now is shown. */
  conflict: boolean;
}

/** A line of the lyrics being corrected, in the place of that line. */
export default function LineEditor({
  draft,
  line,
  bilingual,
  saving,
  onChange,
  onSave,
  onCancel,
  onGlossary,
}: {
  draft: LineDraft;
  line: LyricsLine;
  bilingual: boolean;
  saving: boolean;
  onChange: (change: Partial<LineDraft>) => void;
  onSave: () => void;
  onCancel: () => void;
  onGlossary: () => void;
}) {
  const t = useT();
  const ready = draft.text.trim() !== '' && !saving;
  const save = () => {
    if (ready) onSave();
  };
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key !== 'Escape' || event.nativeEvent.isComposing) return;
    // the same key press would close the question that `onCancel` opens
    event.preventDefault();
    onCancel();
  };
  return (
    <div
      onKeyDown={onKeyDown}
      className="flex w-full flex-col gap-3 rounded-control bg-accent-soft p-3"
    >
      {draft.conflict ? (
        <p role="alert" className="text-small text-ink">
          {t('lyrics-line-conflict')}{' '}
          <bdi className="font-[560]">
            {[line.text, line.translation].filter(Boolean).join(' / ') || '♪'}
          </bdi>
        </p>
      ) : null}
      <TextField
        label={t(bilingual ? 'lyrics-line-original' : 'lyrics-line-text')}
        value={draft.text}
        maxLength={MAX_TEXT}
        autoFocus
        onChange={(text) => onChange({ text })}
        onEnter={save}
      />
      {bilingual ? (
        <TextField
          label={t('lyrics-line-translation')}
          value={draft.translation}
          maxLength={MAX_TEXT}
          onChange={(translation) => onChange({ translation })}
          onEnter={save}
        />
      ) : null}
      <div className="flex flex-wrap justify-end gap-2">
        <Button variant="ghost" className="me-auto" onClick={onGlossary}>
          {t('glossary-add-line')}
        </Button>
        <Button variant="ghost" onClick={onCancel}>
          {t('cancel-button')}
        </Button>
        <Button variant="primary" disabled={!ready} loading={saving} onClick={save}>
          {t('save-button')}
        </Button>
      </div>
    </div>
  );
}
