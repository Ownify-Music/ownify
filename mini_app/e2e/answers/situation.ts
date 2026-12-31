export interface Situation {
  locale: string;
  theme: 'light' | 'dark';
  /** The picture being taken: a module's answers may differ by it. */
  screen?: string;
  /** An empty library, a Navidrome that does not answer. */
  library?: 'empty' | 'down';
  /** Nothing is known about the artist, or not yet. */
  artist?: 'pending' | 'unknown';
  /** A track that is not measured yet, or that no request knows. */
  track?: 'pending' | 'unknown';
  /** Similar tracks are still being read. */
  similar?: 'pending';
  /** A track without words. */
  lyrics?: 'instrumental' | 'not_found';
  /** Somebody corrected a line of the lyrics. */
  edited?: boolean;
  /** The server keeps translation off. */
  translationOff?: boolean;
  /** Somebody else's request holds the files. */
  deletion?: 'refused';
  /** The user is no administrator. */
  guest?: true;
  /** Nobody is signed in. */
  signedOut?: true;
  /** Little space is left on the disk. */
  diskLow?: true;
  /** The import of own files: under way, or never started. */
  inbox?: 'running' | 'new';
  modules: string[];
  /** Containers of modules that offer settings and actions. */
  containers?: 'one' | 'many';
}

/** A path below `/api/v1/tma` → its answer; a number is a status of refusal. */
export type Answers = Record<string, unknown>;
