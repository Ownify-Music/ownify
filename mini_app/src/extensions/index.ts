/**
 * Extensions of the Mini App.
 *
 * An extension is a module folder `extensions/<name>/` at the top of the
 * repository; its Mini App part `extensions/<name>/mini_app/` is copied to
 * `src/extensions/<name>/` before `dev` and `build`
 * (`scripts/collect-extensions.mjs`). Its `index.ts` (or `index.tsx`)
 * default-exports an `OwnifyExtension`: routes under the app layout,
 * navigation items, home tiles, captions of request statuses and components
 * for named slots. An absent module simply adds nothing, and a module the
 * server does not enable (`ENABLED_EXTENSIONS`, read through
 * `providers/ExtensionsProvider`) shows nothing either. Features read the
 * collected contributions from here and never import an extension folder; an
 * extension imports only `ui/`, `api/`, `hooks/`, `i18n/` and this module's types
 * (checked by `scripts/check_feature_imports.py`).
 */
import { createElement, type ComponentType } from 'react';
import type { RouteObject } from 'react-router-dom';
import type {
  HomeTile,
  NavItem,
  OwnifyExtension,
  SlotName,
  SlotProps,
  StatusCaption,
  StorageAreaCaption,
} from './types';
import { EnabledOnly, enabledExtensionNames } from '../providers/ExtensionsProvider';

const modules = import.meta.glob<{ default: OwnifyExtension }>('./*/index.{ts,tsx}', {
  eager: true,
});

/** Every extension found at build time, in folder-name order. */
export const extensions: OwnifyExtension[] = Object.keys(modules)
  .sort()
  .map((path) => modules[path].default);

/** The extensions the server enables. */
function active(): OwnifyExtension[] {
  const enabled = enabledExtensionNames();
  return extensions.filter((extension) => enabled.has(extension.name));
}

/** Every extension's routes; a page of a disabled one is a 404. */
export function extensionRoutes(): (RouteObject & { module: string })[] {
  return extensions.flatMap((extension) =>
    (extension.routes ?? []).map((route) => ({
      ...route,
      module: extension.name,
      element: createElement(EnabledOnly, {
        name: extension.name,
        children: route.element,
      }),
    })),
  );
}

export function extensionNav(): NavItem[] {
  return active().flatMap((extension) => extension.nav ?? []);
}

export function extensionHomeTiles(): HomeTile[] {
  return active().flatMap((extension) => extension.homeTiles ?? []);
}

export function extensionStatuses(): Record<string, StatusCaption> {
  return Object.assign({}, ...active().map((extension) => extension.statuses ?? {}));
}

export function extensionStorageAreas(): Record<string, StorageAreaCaption> {
  return Object.assign({}, ...active().map((extension) => extension.storageAreas ?? {}));
}

/** The stages extensions put between Queued and Importing. */
export function extensionSteps(): string[] {
  return active().flatMap((extension) => extension.steps ?? []);
}

export function slotComponents<Name extends SlotName>(
  name: Name,
): ComponentType<SlotProps[Name]>[] {
  return active().flatMap(
    (extension) =>
      (extension.slots?.[name] ?? []) as ComponentType<SlotProps[Name]>[],
  );
}
