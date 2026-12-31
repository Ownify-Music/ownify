import type { LyricsLine, TrackLyricsText } from '../../api/types';
import { ApiError } from '../../api/client';
import { useDraft } from '../../hooks/useDraft';
import { useErrorText } from '../../i18n/useErrorText';
import { useT } from '../../i18n/useT';
import { useToast } from '../../providers/ToastProvider';
import { useLineEdit, useTrackLyrics } from './hooks';
import type { LineDraft } from './LineEditor';

/** Where the edited line stands now; -1 when it is gone. */
export function draftPosition(lines: LyricsLine[], draft: LineDraft): number {
  const exact = lines.findIndex(
    (line) => line.index === draft.index && line.time_ms === draft.time_ms,
  );
  return exact >= 0 ? exact : lines.findIndex((line) => line.index === draft.index);
}

/** One line at a time is corrected; typed text is given up only on purpose. */
export function useLineEditing(songId: string, lyrics: TrackLyricsText) {
  const t = useT();
  const toast = useToast();
  const errorText = useErrorText();
  const query = useTrackLyrics(songId);
  const edit = useLineEdit(songId);
  const editor = useDraft<LineDraft>(
    (now, opened) => now.text !== opened.text || now.translation !== opened.translation,
  );
  const { draft, close, change } = editor;

  const open = (line: LyricsLine) =>
    editor.leave(() =>
      editor.open({
        index: line.index,
        time_ms: line.time_ms,
        text: line.text,
        translation: line.translation ?? '',
        version: lyrics.version ?? '',
        conflict: false,
      }),
    );

  const save = () => {
    if (!draft) return;
    const { index, text, translation, version } = draft;
    edit.mutate(
      {
        version,
        index,
        text: text.trim(),
        translation: lyrics.bilingual ? translation.trim() : null,
      },
      {
        onSuccess: () => {
          close();
          toast(t('lyrics-line-saved'));
        },
        onError: (error) => {
          if (!(error instanceof ApiError && error.code === 'lyrics_changed')) {
            toast(errorText(error));
            return;
          }
          void query.refetch().then(({ data }) => {
            // the typed text stays only where its line still is
            if (!data?.version || draftPosition(data.lines, draft) < 0) {
              close();
              toast(errorText(error));
            } else {
              change({ version: data.version, conflict: true });
            }
          });
        },
      },
    );
  };

  return { ...editor, open, save, saving: edit.isPending };
}
