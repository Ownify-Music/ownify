let initDataRaw = '';

export function setInitDataRaw(raw: string): void {
  initDataRaw = raw;
}

export type AuthErrorStatus = 401 | 403;

type AuthErrorHandler = (status: AuthErrorStatus) => void;

let authErrorHandler: AuthErrorHandler | null = null;

export function setAuthErrorHandler(handler: AuthErrorHandler | null): void {
  authErrorHandler = handler;
}

function notifyAuthError(status: AuthErrorStatus): void {
  authErrorHandler?.(status);
}

/** Why the server refused. */
export interface Refusal {
  /** Stable; `null` when the answer is not the backend's. */
  code: string | null;
  params: Record<string, unknown>;
  /** English, for logs. */
  detail: string | null;
}

/** A failed call. `useErrorText()` turns it into a text for the user. */
export class ApiError extends Error {
  readonly status: number;
  /** Id of the text that explains the failure when the server gave no reason. */
  readonly textId: string | null;
  readonly code: string | null;
  readonly params: Record<string, unknown>;
  readonly detail: string | null;

  constructor(status: number, reason: string | Refusal) {
    const refusal = typeof reason === 'string' ? null : reason;
    super(
      `${refusal?.detail ?? refusal?.code ?? String(reason)} (HTTP ${status})`,
    );
    this.name = 'ApiError';
    this.status = status;
    this.textId = refusal ? null : (reason as string);
    this.code = refusal?.code ?? null;
    this.params = refusal?.params ?? {};
    this.detail = refusal?.detail ?? null;
  }
}

const BASE_PATH = '/api/v1/tma';

// The only 403 that means "this Telegram user may not use Ownify"; any other
// (somebody else's request) is shown by the page.
const USER_NOT_ALLOWED = 'user_not_allowed';
// the only 401 that is about what was typed, not about who asks
const WRONG_CODE = 'code_invalid';

async function readRefusal(response: Response): Promise<Refusal> {
  // not JSON: the answer of a proxy
  const body = (await response.json().catch(() => null)) as {
    detail?: unknown;
    code?: unknown;
    params?: unknown;
  } | null;
  const detail = body?.detail;
  const code = body?.code;
  const params = body?.params;
  return {
    code: typeof code === 'string' ? code : null,
    params:
      params && typeof params === 'object' ? (params as Record<string, unknown>) : {},
    detail: typeof detail === 'string' ? detail : null,
  };
}

async function call(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  // no other site can add it: a call with the cookie of a browser needs it
  headers.set('X-Ownify-App', '1');
  if (initDataRaw) {
    headers.set('X-Telegram-Init-Data', initDataRaw);
  }

  let response: Response;
  try {
    response = await fetch(`${BASE_PATH}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, 'error-unreachable');
  }

  if (!response.ok) {
    const refusal = await readRefusal(response);
    if (response.status === 401 && refusal.code !== WRONG_CODE) {
      notifyAuthError(401);
      throw new ApiError(401, 'error-session-expired');
    }
    if (refusal.code === USER_NOT_ALLOWED) {
      notifyAuthError(403);
    }
    throw new ApiError(
      response.status,
      refusal.code || refusal.detail ? refusal : 'error-unreachable',
    );
  }
  return response;
}

export async function tmaFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await call(path, init);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

/** A file: an element of the page could not send who asks for it. */
export async function tmaBlob(path: string): Promise<Blob> {
  return (await call(path)).blob();
}

/** An answer that goes on; `signal` ends it. */
export function tmaStream(path: string, signal: AbortSignal): Promise<Response> {
  return call(path, { signal, headers: { Accept: 'text/event-stream' } });
}

export function tmaGet<T>(path: string): Promise<T> {
  return tmaFetch<T>(path);
}

function send<T>(method: string, path: string, body?: unknown): Promise<T> {
  if (body === undefined) return tmaFetch<T>(path, { method });
  return tmaFetch<T>(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function tmaPost<T>(path: string, body: unknown): Promise<T> {
  return send<T>('POST', path, body);
}

export function tmaPut<T>(path: string, body?: unknown): Promise<T> {
  return send<T>('PUT', path, body);
}

export function tmaPatch<T>(path: string, body: unknown): Promise<T> {
  return send<T>('PATCH', path, body);
}

export function tmaDelete<T = void>(path: string): Promise<T> {
  return send<T>('DELETE', path);
}

export function coverArtUrl(coverArtId: string, size: number): string {
  return `${BASE_PATH}/cover-art?id=${encodeURIComponent(coverArtId)}&size=${size}`;
}

/** The sizes the server keeps covers in. */
const COVER_ART_SIZES = [150, 300, 600, 1200];

/** `srcset` of a cover: the browser takes the size the screen needs. */
export function coverSrcSet(coverArtId: string): string {
  return COVER_ART_SIZES.map((size) => `${coverArtUrl(coverArtId, size)} ${size}w`).join(
    ', ',
  );
}
