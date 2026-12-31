import type { RouteObject } from 'react-router-dom';

/**
 * Whether `path` is a page of the module `name`: what a container asks to open
 * may lead to its own pages only.
 */
export function ownsPath(
  routes: (RouteObject & { module?: string })[],
  name: string,
  path: string,
): boolean {
  const pathname = path.split(/[?#]/)[0];
  if (!/^\/[^/\\]/.test(path) || pathname.split('/').includes('..')) return false;
  return routes.some((route) => {
    if (route.module !== name || !route.path) return false;
    const base = `/${route.path.replace(/^\/|\/?[:*].*$/g, '')}`;
    return base !== '/' && (pathname === base || pathname.startsWith(`${base}/`));
  });
}
