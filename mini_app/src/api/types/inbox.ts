export interface InboxLeftFile {
  /** Relative to the import folder. */
  path: string;
  /** Why: `conflict`, `unknown`, `unreadable`, `not_replaced`, `failed`. */
  outcome: string;
  /** The file of the library that is in the way. */
  existing: string | null;
}

/** An import of own files that runs, or the latest one. */
export interface InboxReport {
  id: string;
  dry_run: boolean;
  /** `running`, `finished`, `cancelled`, `disk_full`, `failed` */
  state: string;
  current: string | null;
  files_total: number;
  files_done: number;
  /** Files that are still being copied into the folder. */
  settling: number;
  /** Outcome → number of files. */
  counts: Record<string, number>;
  left_total: number;
  albums: {
    artist_name: string;
    album_name: string | null;
    title: string | null;
    target: string;
    tracks: number;
  }[];
  left: InboxLeftFile[];
  recognition_failed: boolean;
}

/** `GET /tma/library/import`, for administrators. */
export interface InboxStatus {
  running: boolean;
  folder: string;
  strategy: 'hardlink' | 'copy' | 'move';
  translate: boolean;
  /** The file manager runs. */
  files_enabled: boolean;
  report: InboxReport | null;
}
