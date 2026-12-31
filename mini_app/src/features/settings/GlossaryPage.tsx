import { ArrowRight, BookA, Plus } from 'lucide-react';
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import type { GlossaryHint, GlossaryTerm } from '../../api/types';
import Button from '../../components/Button';
import ConfirmDialog from '../../components/ConfirmDialog';
import DiscardDialog from '../../components/DiscardDialog';
import EmptyState from '../../components/EmptyState';
import ErrorState from '../../components/ErrorState';
import { DirectionalIcon } from '../../components/Icon';
import Notice from '../../components/Notice';
import Page from '../../components/Page';
import PickerButton from '../../components/PickerButton';
import QueryError from '../../components/QueryError';
import RowsCard from '../../components/RowsCard';
import { InfoRow } from '../../components/SettingRow';
import { RowsSkeleton } from '../../components/Skeleton';
import { useDraft, type Draft } from '../../hooks/useDraft';
import { useArtists } from '../../hooks/useLibrary';
import { useSettings } from '../../hooks/useUserSettings';
import { useFormat } from '../../i18n/format';
import { useLyricsLanguages } from '../../i18n/lyricsLanguages';
import { useErrorText } from '../../i18n/useErrorText';
import { useT } from '../../i18n/useT';
import { useToast } from '../../providers/ToastProvider';
import {
  artistOptions,
  chosenOption,
  NEW_TERM,
  termChanged,
  useDeleteTerm,
  useGlossaryArtists,
  useHints,
  useSaveTerm,
  useTerms,
  type TermDraft,
} from './glossary';
import TermForm from './TermForm';

const ROW =
  'flex min-h-11 w-full flex-col justify-center gap-0.5 rounded-control px-3 py-2 text-start hover:bg-surface-2';

function TermRow({ term, onOpen }: { term: GlossaryTerm; onOpen: () => void }) {
  return (
    <button type="button" onClick={onOpen} className={ROW}>
      <span className="flex max-w-full flex-wrap items-center gap-x-2 text-body text-ink">
        <bdi className="min-w-0 font-[560] break-words">{term.original}</bdi>
        <DirectionalIcon icon={ArrowRight} size={16} className="text-faint" />
        <bdi className="min-w-0 break-words">{term.translation}</bdi>
      </span>
      {term.note ? (
        <bdi className="max-w-full text-caption break-words text-muted">{term.note}</bdi>
      ) : null}
    </button>
  );
}

/** Lines that songs of the artist share and translate differently. */
function Hints({
  hints,
  onPick,
}: {
  hints: GlossaryHint[];
  onPick: (hint: GlossaryHint) => void;
}) {
  const t = useT();
  if (hints.length === 0) return null;
  return (
    <section className="flex flex-col gap-2">
      <h2 className="text-section text-ink">{t('glossary-hints-title')}</h2>
      <p className="text-small text-muted">{t('glossary-hints-lead')}</p>
      <ul className="flex flex-col gap-1 rounded-card border border-line bg-surface p-1.5">
        {hints.map((hint) => (
          <li key={hint.original}>
            <button type="button" onClick={() => onPick(hint)} className={ROW}>
              <bdi className="max-w-full text-body font-[560] break-words text-ink">
                {hint.original}
              </bdi>
              {hint.translations.map((translation) => (
                <bdi
                  key={translation}
                  className="max-w-full text-small break-words text-muted"
                >
                  {translation}
                </bdi>
              ))}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** The terms of one artist for one language: added, changed and deleted here. */
function Terms({
  artist,
  language,
  editor,
}: {
  artist: string;
  language: string;
  editor: Draft<TermDraft>;
}) {
  const t = useT();
  const toast = useToast();
  const errorText = useErrorText();
  const terms = useTerms(artist, language);
  const hints = useHints(artist, language);
  const save = useSaveTerm(artist, language);
  const remove = useDeleteTerm();
  const [deleting, setDeleting] = useState<TermDraft | null>(null);
  const [affected, setAffected] = useState(0);
  const { draft } = editor;

  const edit = (next: TermDraft) =>
    editor.leave(() => {
      setAffected(0);
      editor.open(next);
    });
  const onSave = () => {
    if (!draft) return;
    save.mutate(draft, {
      onSuccess: (saved) => {
        editor.close();
        setAffected(saved.affected);
        toast(t('glossary-saved'));
      },
      onError: (error) => toast(errorText(error)),
    });
  };
  const onDelete = () => {
    if (deleting?.id == null) return;
    remove.mutate(deleting.id, {
      onSuccess: editor.close,
      onError: (error) => toast(errorText(error)),
      onSettled: () => setDeleting(null),
    });
  };

  if (terms.isPending) return <RowsSkeleton rows={4} />;
  if (terms.isError) return <QueryError query={terms} />;
  const form = draft ? (
    <TermForm
      draft={draft}
      saving={save.isPending}
      onChange={editor.change}
      onSave={onSave}
      onCancel={() => editor.leave()}
      onDelete={() => setDeleting(draft)}
    />
  ) : null;
  // the edited term may have been deleted by somebody else
  const inPlace = terms.data.some((term) => term.id === draft?.id);
  return (
    <>
      {affected > 0 ? (
        <Notice tone="info">{t('glossary-affected', { count: affected })}</Notice>
      ) : null}
      {form && !inPlace ? form : null}
      {terms.data.length > 0 ? (
        <ul className="flex flex-col gap-1 rounded-card border border-line bg-surface p-1.5">
          {terms.data.map((term) => (
            <li key={term.id}>
              {term.id === draft?.id ? (
                form
              ) : (
                <TermRow
                  term={term}
                  onOpen={() => edit({ ...term, note: term.note ?? '' })}
                />
              )}
            </li>
          ))}
        </ul>
      ) : draft ? null : (
        <EmptyState
          icon={BookA}
          title={t('glossary-empty')}
          hint={t('glossary-empty-hint')}
        />
      )}
      {draft ? null : (
        <Button icon={Plus} className="self-start" onClick={() => edit(NEW_TERM)}>
          {t('glossary-add-button')}
        </Button>
      )}
      <Hints
        hints={hints.data ?? []}
        onPick={({ original, translations }) =>
          edit({ ...NEW_TERM, original, translation: translations[0] ?? '' })
        }
      />
      <ConfirmDialog
        open={deleting !== null}
        title={t('glossary-delete-title')}
        names={deleting ? [deleting.original] : []}
        confirm={t('delete-button')}
        danger
        pending={remove.isPending}
        onConfirm={onDelete}
        onClose={() => setDeleting(null)}
      >
        <p className="text-small text-muted">{t('glossary-delete-hint')}</p>
      </ConfirmDialog>
    </>
  );
}

/** How words of an artist's songs are translated, for everybody on the server. */
export default function GlossaryPage() {
  const t = useT();
  const format = useFormat();
  const errorText = useErrorText();
  const [params, setParams] = useSearchParams();
  const settings = useSettings();
  const languages = useLyricsLanguages(settings.data);
  const glossary = useGlossaryArtists();
  const library = useArtists();
  const editor = useDraft<TermDraft>(termChanged);

  const withTerms = glossary.data?.artists ?? [];
  const artist = params.get('artist') ?? withTerms[0]?.name ?? '';
  const language = params.get('language') ?? settings.data?.values.target_language ?? '';
  const choose = (key: string, value: string) =>
    editor.leave(() =>
      setParams(
        (old) => {
          const next = new URLSearchParams(old);
          next.set('artist', artist);
          next.set(key, value);
          return next;
        },
        { replace: true },
      ),
    );
  const artists = artistOptions(withTerms, library.data?.items ?? [], artist, (count) =>
    t('glossary-terms', { count }),
  );
  const artistPicker = {
    title: t('glossary-artist'),
    options: artists,
    value: chosenOption(artists, artist),
    onPick: (name: string) => choose('artist', name),
  };
  const failed = glossary.error ?? settings.error;

  return (
    <Page title={t('glossary-title')} width="text">
      <p className="text-body text-muted">{t('glossary-lead')}</p>
      {failed ? (
        <ErrorState
          message={errorText(failed)}
          onRetry={() => {
            void glossary.refetch();
            void settings.refetch();
          }}
        />
      ) : glossary.isPending || settings.isPending ? (
        <RowsSkeleton rows={4} />
      ) : (
        <>
          <RowsCard>
            <InfoRow label={t('glossary-artist')}>
              <PickerButton className="max-w-full" {...artistPicker}>
                <bdi className="break-words">{artist || t('glossary-choose')}</bdi>
              </PickerButton>
            </InfoRow>
            <InfoRow label={t('settings-lyrics-language')}>
              <PickerButton
                title={t('settings-lyrics-language')}
                options={languages}
                value={language}
                onPick={(code) => choose('language', code)}
              >
                {format.languageName(language)}
              </PickerButton>
            </InfoRow>
          </RowsCard>
          {artist ? (
            <Terms
              key={`${artist}\n${language}`}
              artist={artist}
              language={language}
              editor={editor}
            />
          ) : (
            <EmptyState
              icon={BookA}
              title={t('glossary-empty')}
              hint={t('glossary-empty-hint')}
              action={
                <PickerButton {...artistPicker}>{t('glossary-choose')}</PickerButton>
              }
            />
          )}
        </>
      )}
      <DiscardDialog
        open={editor.leaving}
        onDiscard={editor.discard}
        onStay={editor.stay}
      />
    </Page>
  );
}
