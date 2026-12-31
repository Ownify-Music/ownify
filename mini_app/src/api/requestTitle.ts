import { useT } from '../i18n/useT';

export interface TitledRequest {
  artist_name: string | null;
  album_name: string | null;
  request_type?: string;
  track_title?: string | null;
}

/** "Artist — Album" (or "Artist — Track" for a track request) of a request. */
export function requestTitle(request: TitledRequest, unknown: string): string {
  const artist = request.artist_name?.trim() || unknown;
  const track = request.track_title?.trim();
  const name =
    (request.request_type === 'track' ? track : undefined) ||
    request.album_name?.trim() ||
    track;
  return name ? `${artist} — ${name}` : artist;
}

export function useRequestTitle(): (request: TitledRequest) => string {
  const t = useT();
  return (request) => requestTitle(request, t('unknown'));
}
