import { useQuery } from '@tanstack/react-query';
import {
  createContext,
  Fragment,
  useContext,
  useMemo,
  type ReactNode,
} from 'react';
import { tmaGet } from '../api/client';
import NotFoundPage from '../components/NotFoundPage';
import Spinner from '../components/Spinner';

/**
 * Which extensions run on the server. The build holds every extension folder
 * it found; the backend says which of them are enabled
 * (`GET /tma/extensions`), and only those show. Until it answers, none do.
 */
interface ExtensionsState {
  ready: boolean;
  enabled: ReadonlySet<string>;
}

let current: ExtensionsState = { ready: false, enabled: new Set() };

/** The names of the enabled extensions (read by `extensions/index.ts`). */
export function enabledExtensionNames(): ReadonlySet<string> {
  return current.enabled;
}

/** The same for a component: rendered again when the answer arrives. */
export function useEnabledExtensions(): string[] {
  return [...useContext(ExtensionsContext).enabled].sort();
}

const ExtensionsContext = createContext<ExtensionsState>(current);

export function ExtensionsProvider({ children }: { children: ReactNode }) {
  const query = useQuery({
    queryKey: ['extensions'],
    queryFn: () => tmaGet<{ enabled: string[] }>('/extensions'),
    staleTime: Infinity,
  });
  const state = useMemo<ExtensionsState>(
    () => ({
      // an error leaves the extensions hidden: the core still works
      ready: !query.isPending,
      enabled: new Set(query.data?.enabled ?? []),
    }),
    [query.isPending, query.data],
  );
  current = state;
  return (
    <ExtensionsContext.Provider value={state}>
      {/* remounted once the answer arrives, so every reader sees it */}
      <Fragment key={state.ready ? 'ready' : 'waiting'}>{children}</Fragment>
    </ExtensionsContext.Provider>
  );
}

/** An extension's page: shown only while that extension is enabled. */
export function EnabledOnly({ name, children }: { name: string; children: ReactNode }) {
  const { ready, enabled } = useContext(ExtensionsContext);
  if (!ready) {
    return <Spinner />;
  }
  return enabled.has(name) ? <>{children}</> : <NotFoundPage />;
}
