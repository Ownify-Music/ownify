import type { KeyboardEvent } from 'react';
import Button from '../../components/Button';
import TextField from '../../components/TextField';
import { useT } from '../../i18n/useT';
import type { TermDraft } from './glossary';

const MAX_TEXT = 80;

/** A term being added or changed, in the place of its row. */
export default function TermForm({
  draft,
  saving,
  onChange,
  onSave,
  onCancel,
  onDelete,
}: {
  draft: TermDraft;
  saving: boolean;
  onChange: (change: Partial<TermDraft>) => void;
  onSave: () => void;
  onCancel: () => void;
  onDelete: () => void;
}) {
  const t = useT();
  const ready = draft.original.trim() !== '' && draft.translation.trim() !== '' && !saving;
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
      <div className="grid grid-cols-1 gap-3 @medium:grid-cols-2">
        <TextField
          label={t('lyrics-line-original')}
          value={draft.original}
          maxLength={MAX_TEXT}
          autoFocus
          onChange={(original) => onChange({ original })}
          onEnter={save}
        />
        <TextField
          label={t('lyrics-line-translation')}
          value={draft.translation}
          maxLength={MAX_TEXT}
          onChange={(translation) => onChange({ translation })}
          onEnter={save}
        />
      </div>
      <TextField
        label={t('glossary-note')}
        placeholder={t('glossary-note-example')}
        value={draft.note}
        maxLength={MAX_TEXT}
        onChange={(note) => onChange({ note })}
        onEnter={save}
      />
      <div className="flex flex-wrap justify-end gap-2">
        {draft.id === null ? null : (
          <Button variant="ghost" className="me-auto" onClick={onDelete}>
            {t('delete-button')}
          </Button>
        )}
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
