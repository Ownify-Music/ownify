import { Languages, RotateCcw, Trash2 } from 'lucide-react';
import { useState } from 'react';
import type { TmaAlbumDetail, TmaSong } from '../../api/types';
import LyricsLanguagePicker from '../../components/LyricsLanguagePicker';
import SelectionBar, { BarAction } from '../../components/SelectionBar';
import { useLyricsRun } from '../../hooks/useLyricsActions';
import { useSettings } from '../../hooks/useUserSettings';
import { useT } from '../../i18n/useT';
import { isUntranslated } from './hooks';

/** What can be done with the chosen songs. */
export default function SongsBar({
  album,
  chosen,
  onDone,
  onDelete,
}: {
  album: TmaAlbumDetail;
  chosen: TmaSong[];
  onDone: () => void;
  onDelete: () => void;
}) {
  const t = useT();
  return (
    <SelectionBar count={chosen.length} onCancel={onDone}>
      {album.request_id ? (
        <SongsLyrics requestId={album.request_id} chosen={chosen} onDone={onDone} />
      ) : null}
      <BarAction
        icon={Trash2}
        label={t('delete-button')}
        disabled={chosen.length === 0}
        onClick={onDelete}
      />
    </SelectionBar>
  );
}

const rowIds = (songs: TmaSong[]) =>
  songs.map((song) => song.track_id).filter((id) => id !== null);

/** The lyrics of the chosen songs that the user's own request brought. */
function SongsLyrics({
  requestId,
  chosen,
  onDone,
}: {
  requestId: string;
  chosen: TmaSong[];
  onDone: () => void;
}) {
  const t = useT();
  const settings = useSettings().data;
  const run = useLyricsRun(requestId);
  const [picking, setPicking] = useState(false);
  const own = rowIds(chosen);
  const untranslated = rowIds(chosen.filter(isUntranslated));
  return (
    <>
      <BarAction
        icon={RotateCcw}
        label={t('lyrics-retry-button')}
        disabled={own.length === 0 || run.isPending}
        onClick={() => run.mutate({ tracks: own }, { onSuccess: onDone })}
      />
      {settings && !settings.locked.translation ? (
        <BarAction
          icon={Languages}
          label={t('lyrics-translate-button', { count: untranslated.length })}
          disabled={untranslated.length === 0 || run.isPending}
          onClick={() => setPicking(true)}
        />
      ) : null}
      <LyricsLanguagePicker
        open={picking}
        onPick={(language) =>
          run.mutate({ language, tracks: untranslated }, { onSuccess: onDone })
        }
        onClose={() => setPicking(false)}
      />
    </>
  );
}
