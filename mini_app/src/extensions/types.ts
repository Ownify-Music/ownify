import type { LucideIcon } from 'lucide-react';
import type { ComponentType } from 'react';
import type { RouteObject } from 'react-router-dom';
import type {
  DeletionPreview,
  QueueItem,
  RequestDetail,
  TmaAlbumDetail,
} from '../api/types';

/** The meaning of a colour: done, needs attention, failed, in progress, neutral. */
export type Tone = 'ok' | 'warn' | 'bad' | 'info' | 'idle';

/** A navigation entry; an extension's stand after Queue. */
export interface NavItem {
  to: string;
  /** Message id. */
  label: string;
  icon: LucideIcon;
  end?: boolean;
}

/**
 * Columns a tile takes of the home grid's 2 / 4 / 6 (phone / tablet / wide):
 * `w2` 2/2/2, `w3` 2/2/3, `w4` 2/4/4, `w6` 2/4/6.
 */
export type TileSpan = 'w2' | 'w3' | 'w4' | 'w6';

/** A block of the home page. */
export interface HomeTile {
  key: string;
  span: TileSpan;
  component: ComponentType;
}

/** An area of the disk in Settings → Storage: ids of texts. */
export interface StorageAreaCaption {
  label: string;
  hint?: string;
}

/** How a request status shows. */
export interface StatusCaption {
  /** Message id. */
  label: string;
  tone: Tone;
  /** The stage of a request this status belongs to, when it is none itself. */
  step?: string;
  /** Requests in this status wait for the user: they count into the Queue badge. */
  waitsForUser?: true;
}

/** An artist of the library, by its id there. */
export interface ArtistRef {
  id: string;
  name: string;
}

/** Props each named slot passes to its components. */
export interface SlotProps {
  /** blocks of the request page, below its title */
  'request.detail': { request: RequestDetail };
  /** what a playlist request brings, in place of its tracks */
  'request.parts': { request: RequestDetail };
  /** inline notes of a queue row, next to its age */
  'queue.item': { item: QueueItem };
  /** buttons beside an artist's name */
  'artist.actions': { artist: ArtistRef };
  /** sections of the artist page, after the albums of the library */
  'artist.detail': { artist: ArtistRef };
  /** entries of the album page's further actions (`SheetAction`); `close`
   * closes their sheet */
  'album.actions': { album: TmaAlbumDetail; close: () => void };
  /** chips beside the format of an album */
  'album.badges': { album: TmaAlbumDetail };
  /** results of the search page after the library's; `query` is the
   * submitted value (possibly a link), empty before the first search */
  'search.results': { query: string };
  /** what can be done with a track that is not in the library; `link` is its
   * page in a catalog, null when only its names are known */
  'suggestion.actions': { track: { artist: string; title: string; link: string | null } };
  /** a sentence about what else a deletion does, in its question */
  'deletion.note': { preview: DeletionPreview };
  /** what else fills an empty library, next to "Scan library" */
  'library.empty': Record<never, never>;
  /** rows of the settings page's Notifications group: the module's kinds */
  'settings.notifications': Record<never, never>;
  /** groups of the settings page, after the core's */
  'settings.sections': Record<never, never>;
  /** groups of the settings of the server, after the core's */
  'settings.server': Record<never, never>;
  /** rows of the settings page's About group */
  'settings.about': Record<never, never>;
}

export type SlotName = keyof SlotProps;

/** What one extension adds to the Mini App. */
export interface OwnifyExtension {
  name: string;
  routes?: RouteObject[];
  nav?: NavItem[];
  homeTiles?: HomeTile[];
  /** the request statuses the extension adds */
  statuses?: Record<string, StatusCaption>;
  /** what the areas of the disk its backend part adds are called */
  storageAreas?: Record<string, StorageAreaCaption>;
  /**
   * its statuses that are stages of a request, in order: they stand between
   * Queued and Importing
   */
  steps?: string[];
  slots?: { [Name in SlotName]?: ComponentType<SlotProps[Name]>[] };
}
