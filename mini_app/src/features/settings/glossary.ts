import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { tmaDelete, tmaGet, tmaPut } from '../../api/client';
import type {
  GlossaryArtist,
  GlossaryHint,
  GlossaryTerm,
  TmaArtist,
} from '../../api/types';
import type { PickerOption } from '../../components/PickerSheet';

/** A term being typed; `id` is `null` for a new one. */
export interface TermDraft {
  id: number | null;
  original: string;
  translation: string;
  note: string;
}

export const NEW_TERM: TermDraft = { id: null, original: '', translation: '', note: '' };

export const termChanged = (now: TermDraft, opened: TermDraft): boolean =>
  now.original !== opened.original ||
  now.translation !== opened.translation ||
  now.note !== opened.note;

const KEY = 'glossary';

export function useGlossaryArtists() {
  return useQuery({
    queryKey: [KEY],
    queryFn: () => tmaGet<{ artists: GlossaryArtist[] }>('/glossary'),
  });
}

const about = (artist: string, language: string) =>
  `?${new URLSearchParams({ artist, language }).toString()}`;

export function useTerms(artist: string, language: string) {
  return useQuery({
    queryKey: [KEY, 'terms', artist, language],
    queryFn: () => tmaGet<GlossaryTerm[]>(`/glossary/terms${about(artist, language)}`),
    enabled: artist !== '' && language !== '',
  });
}

export function useHints(artist: string, language: string) {
  return useQuery({
    queryKey: [KEY, 'hints', artist, language],
    queryFn: () => tmaGet<GlossaryHint[]>(`/glossary/hints${about(artist, language)}`),
    enabled: artist !== '' && language !== '',
  });
}

export function useSaveTerm(artist: string, language: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, original, translation, note }: TermDraft) =>
      tmaPut<{ term: GlossaryTerm; affected: number }>('/glossary/terms', {
        id,
        artist,
        language,
        original: original.trim(),
        translation: translation.trim(),
        note: note.trim() || null,
      }),
    onSuccess: () => client.invalidateQueries({ queryKey: [KEY] }),
  });
}

export function useDeleteTerm() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => tmaDelete(`/glossary/terms/${id}`),
    // also after a refusal: somebody else may have deleted it
    onSettled: () => client.invalidateQueries({ queryKey: [KEY] }),
  });
}

const same = (a: string, b: string) => a.toLowerCase() === b.toLowerCase();

/** The artists with terms first, then the library's; the chosen one is among them. */
export function artistOptions(
  withTerms: GlossaryArtist[],
  library: Pick<TmaArtist, 'name'>[],
  chosen: string,
  caption: (terms: number) => string,
): PickerOption[] {
  const options: PickerOption[] = withTerms.map(({ name, terms }) => ({
    value: name,
    label: name,
    caption: caption(terms),
  }));
  const names = [chosen, ...library.map((artist) => artist.name)];
  const known = new Set(withTerms.map((artist) => artist.name.toLowerCase()));
  for (const name of names) {
    if (name === '' || known.has(name.toLowerCase())) continue;
    known.add(name.toLowerCase());
    options.push({ value: name, label: name });
  }
  return options;
}

/** The option that is the chosen artist, however the name is written. */
export function chosenOption(options: PickerOption[], artist: string): string | null {
  return options.find((option) => same(option.value, artist))?.value ?? null;
}
