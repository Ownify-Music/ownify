/** Addresses of the app's pages. */

export const albumPath = (id: string) => `/library/album/${encodeURIComponent(id)}`;

export const trackPath = (albumId: string, id: string) =>
  `${albumPath(albumId)}/track/${encodeURIComponent(id)}`;

export const singPath = (albumId: string, id: string) => `${trackPath(albumId, id)}/sing`;

export const artistPath = (id: string) => `/library/artist/${encodeURIComponent(id)}`;

export const requestPath = (id: string) => `/queue/${encodeURIComponent(id)}`;

export const glossaryPath = (artist: string | null) =>
  `/settings/glossary${artist ? `?${new URLSearchParams({ artist }).toString()}` : ''}`;
