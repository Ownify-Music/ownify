/**
 * The items of all pages read so far. The list moves while it is read: one
 * that a later page repeats shows once, where it was first.
 */
export function itemsOnce<T>(
  pages: { items: T[] }[] | undefined,
  idOf: (item: T) => string,
): T[] {
  const byId = new Map<string, T>();
  for (const page of pages ?? []) {
    for (const item of page.items) byId.set(idOf(item), item);
  }
  return [...byId.values()];
}
