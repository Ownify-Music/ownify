import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { glossaryPath } from '../../api/paths';
import type { LyricsLine, TrackLyricsText } from '../../api/types';
import Button from '../../components/Button';
import DiscardDialog from '../../components/DiscardDialog';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';
import LineEditor from './LineEditor';
import { draftPosition, useLineEditing } from './useLineEditing';

/** As many lines are shown before the whole text is asked for. */
export const FIRST_LINES = 12;
/** Folding away less than this is not worth a button. */
const SPARE = 4;

/** How many lines a folded text shows. */
export function foldedCount(total: number): number {
  return total <= FIRST_LINES + SPARE ? total : FIRST_LINES;
}

/** The time of a line, its text and the translation under it. */
function LineText({ line }: { line: LyricsLine }) {
  const format = useFormat();
  return (
    <>
      {line.time_ms === null ? null : (
        <span className="w-9 shrink-0 pt-0.5 text-end text-caption text-faint tabular-nums">
          {format.duration(Math.floor(line.time_ms / 1000) * 1000)}
        </span>
      )}
      <span className="flex min-w-0 flex-1 flex-col">
        <span dir="auto" className="text-body break-words text-ink">
          {line.text || (line.time_ms === null ? '' : '♪')}
        </span>
        {line.translation ? (
          <span dir="auto" className="text-small break-words text-muted">
            {line.translation}
          </span>
        ) : null}
      </span>
    </>
  );
}

/** The lines with their times; a tap on one corrects it. */
export default function LyricsView({
  songId,
  artist,
  lyrics,
}: {
  songId: string;
  artist: string | null;
  lyrics: TrackLyricsText;
}) {
  const t = useT();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const editing = useLineEditing(songId, lyrics);
  const { lines, editable, bilingual } = lyrics;
  const count = foldedCount(lines.length);
  const shown = open ? lines : lines.slice(0, count);
  const { draft } = editing;
  const edited = draft ? draftPosition(lines, draft) : -1;
  return (
    <div className="flex flex-col items-start gap-3">
      {editable ? (
        <p className="text-small text-muted">{t('lyrics-edit-hint')}</p>
      ) : null}
      <ol className={`flex w-full flex-col ${editable ? '' : 'gap-2'}`}>
        {shown.map((line, position) => (
          <li key={position} className="flex min-h-3">
            {draft && position === edited ? (
              <LineEditor
                draft={draft}
                line={line}
                bilingual={bilingual}
                saving={editing.saving}
                onChange={editing.change}
                onSave={editing.save}
                onCancel={() => editing.leave()}
                onGlossary={() => editing.leave(() => navigate(glossaryPath(artist)))}
              />
            ) : editable && (line.text || line.time_ms !== null) ? (
              <button
                type="button"
                onClick={() => editing.open(line)}
                className="-mx-2 flex min-h-8 min-w-0 flex-1 gap-3 rounded-small px-2 py-1 text-start hover:bg-surface-2"
              >
                <LineText line={line} />
              </button>
            ) : (
              <span className="flex min-w-0 flex-1 gap-3">
                <LineText line={line} />
              </span>
            )}
          </li>
        ))}
      </ol>
      {count < lines.length ? (
        <Button size="sm" onClick={() => setOpen((value) => !value)}>
          {t(open ? 'show-less-button' : 'track-lyrics-all')}
        </Button>
      ) : null}
      <DiscardDialog
        open={editing.leaving}
        onDiscard={editing.discard}
        onStay={editing.stay}
      />
    </div>
  );
}
