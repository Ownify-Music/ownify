/** The shortest search the server takes. */
export const MIN_QUERY_LENGTH = 3;
// the longest one
export const MAX_QUERY_LENGTH = 200;
// a pasted link may be longer than a search; an extension may act on it
export const MAX_INPUT_LENGTH = 2048;

/** A value starting with http(s):// is a link, never a search. */
export function isLink(value: string): boolean {
  return /^https?:\/\/\S+$/i.test(value);
}

/** Whether the library can be asked for this. */
export function isSearchable(query: string): boolean {
  return (
    query.length >= MIN_QUERY_LENGTH && query.length <= MAX_QUERY_LENGTH && !isLink(query)
  );
}
