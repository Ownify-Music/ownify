/** An artist with terms, in all languages together. */
export interface GlossaryArtist {
  key: string;
  name: string;
  terms: number;
}

/** How a word of an artist's songs is translated. */
export interface GlossaryTerm {
  id: number;
  original: string;
  translation: string;
  note: string | null;
}

/** A line several songs share, with its different translations. */
export interface GlossaryHint {
  original: string;
  translations: string[];
  songs: number;
}
