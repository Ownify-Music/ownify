import { useQuery } from '@tanstack/react-query';
import { Languages, RotateCcw } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import { tmaGet } from '../api/client';
import type { TranslationEstimate } from '../api/types';
import { useLyricsRun } from '../hooks/useLyricsActions';
import { useSettings } from '../hooks/useUserSettings';
import { estimateText } from '../i18n/estimate';
import { useFormat } from '../i18n/format';
import { useT } from '../i18n/useT';
import Button from './Button';
import LyricsLanguagePicker from './LyricsLanguagePicker';
import MoreActions, { SheetAction } from './MoreActions';

interface LyricsActionsProps {
  requestId: string;
  /** Tracks whose lyrics are in the original only. */
  untranslated: number;
  /** All tracks: a new translation of everything takes them. */
  tracks: number;
  /** A run is going on: another one has to wait. */
  busy?: boolean;
  /** Actions of another kind, after the lyrics'. */
  more?: (close: () => void) => ReactNode;
}

/**
 * What can be done with the lyrics of a request: `Translate` for the tracks
 * without a translation, and behind "More" a second try for what failed and a
 * new translation of everything.
 */
export default function LyricsActions({
  requestId,
  untranslated,
  tracks,
  busy = false,
  more,
}: LyricsActionsProps) {
  const t = useT();
  const format = useFormat();
  const settings = useSettings().data;
  const run = useLyricsRun(requestId);
  const [picking, setPicking] = useState<'new' | 'all' | null>(null);
  // the server switched translation off: only the search for lyrics is left
  const canTranslate = settings !== undefined && !settings.locked.translation;
  const estimate = useQuery({
    queryKey: ['translation-estimate'],
    queryFn: () => tmaGet<TranslationEstimate>('/translation-estimate'),
    enabled: picking !== null,
    staleTime: 60_000,
    retry: false,
  }).data;
  const wanted = picking === 'all' ? tracks : untranslated;
  const disabled = busy || run.isPending;

  return (
    <>
      {untranslated > 0 && canTranslate ? (
        <Button
          variant="primary"
          icon={Languages}
          disabled={busy}
          loading={run.isPending}
          onClick={() => setPicking('new')}
        >
          {t('lyrics-translate-button', { count: untranslated })}
        </Button>
      ) : null}
      <MoreActions>
        {(close) => (
          <>
            <SheetAction
              title={t('lyrics-retry-button')}
              hint={t('lyrics-retry-hint')}
              icon={RotateCcw}
              disabled={disabled}
              onClick={() => {
                close();
                run.mutate({});
              }}
            />
            {canTranslate ? (
              <SheetAction
                title={t('lyrics-retranslate-button')}
                hint={t('lyrics-retranslate-hint')}
                icon={Languages}
                disabled={disabled}
                onClick={() => {
                  close();
                  setPicking('all');
                }}
              />
            ) : null}
            {more?.(close)}
          </>
        )}
      </MoreActions>
      <LyricsLanguagePicker
        open={picking !== null}
        note={
          estimate && wanted > 0 ? estimateText(t, format, estimate, wanted) : undefined
        }
        onPick={(language) => run.mutate({ language, force: picking === 'all' })}
        onClose={() => setPicking(null)}
      />
    </>
  );
}
