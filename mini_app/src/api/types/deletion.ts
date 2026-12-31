/** Albums and songs of the library, by their ids there. */
export interface DeletionTargets {
  albums: string[];
  songs: string[];
}

export interface DeletionPreview {
  items: {
    kind: 'album' | 'track';
    id: string | null;
    title: string | null;
    artist: string | null;
    tracks: number;
  }[];
  tracks: number;
  /** What the disk gets back. */
  free_bytes: number;
  /** What stays taken: the files have another name on the disk. */
  shared_bytes: number;
  /** Tracks whose files no request knows; they stay. */
  unknown_tracks: number;
  requested_by_others: boolean;
}

export interface DeletionResult extends DeletionPreview {
  /** Titles of the files that could not be removed. */
  failed: string[];
}
