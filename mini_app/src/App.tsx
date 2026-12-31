import { CloudOff, LockKeyhole, Send } from 'lucide-react';
import { useCallback, useMemo, useRef, useState, type ReactNode } from 'react';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import { ApiError } from './api/client';
import Button from './components/Button';
import FullState from './components/FullState';
import { Skeleton } from './components/Skeleton';
import { extensionNav, extensionStatuses } from './extensions';
import SignInPage from './features/sign-in/SignInPage';
import { useAppliedTheme } from './hooks/useAppliedTheme';
import { BackLinkContext, useBackButton, useMouseHistory } from './hooks/useBack';
import { useMe } from './hooks/useMe';
import { useQueue } from './hooks/useQueue';
import { useT } from './i18n/useT';
import { LibraryScanProvider } from './providers/LibraryScanProvider';
import { LiveUpdatesProvider } from './providers/LiveUpdatesProvider';
import { useSurroundings } from './providers/SurroundingsProvider';
import { ToastProvider } from './providers/ToastProvider';
import DevBadge from './shell/DevBadge';
import Navigation from './shell/Navigation';
import { navigationItems, parentOf } from './shell/places';
import { useScrollMemory } from './shell/useScrollMemory';

const BADGE_POLL_MS = 30_000;

/**
 * The window of the app: the container whose width the layout follows, with
 * the safe areas around it. Pages scroll inside, so nothing here is `fixed`.
 */
function Frame({ children }: { children: ReactNode }) {
  const me = useMe();
  return (
    <div className="@container relative flex h-dvh flex-col overflow-hidden bg-bg pt-(--inset-top) text-ink">
      <DevBadge me={me.data} />
      {children}
    </div>
  );
}

/** Requests that wait for the user's answer; the statuses are the extensions'. */
function useWaiting(): number {
  const queue = useQueue(BADGE_POLL_MS);
  const statuses = extensionStatuses();
  return (queue.data?.items ?? []).filter((item) => statuses[item.status]?.waitsForUser)
    .length;
}

function Shell({ loading }: { loading: boolean }) {
  const { pathname, key } = useLocation();
  const navigate = useNavigate();
  const { ownBackButton } = useSurroundings();
  const waiting = useWaiting();
  const area = useRef<HTMLElement>(null);
  useScrollMemory(area);

  // read while rendering: which extensions run is known only once the server
  // has answered
  const items = navigationItems(extensionNav());
  const parent = parentOf(pathname, items);
  const opened = key === 'default';
  const leave = useCallback(() => {
    // the first page of a visit was opened by a link: nothing is before it
    if (opened && parent) navigate(parent, { replace: true });
    else navigate(-1);
  }, [navigate, opened, parent]);
  const goBack = parent === null ? null : leave;
  useBackButton(goBack);
  useMouseHistory(
    // a page of the navigation that opened the visit has nothing before it
    () => {
      if (!opened || parent) leave();
    },
    () => navigate(1),
  );
  const backLink = useMemo(
    () => (ownBackButton ? null : goBack),
    [ownBackButton, goBack],
  );

  return (
    <BackLinkContext.Provider value={backLink}>
      <ToastProvider>
        <LibraryScanProvider>
          <div className="flex min-h-0 flex-1 flex-col-reverse @medium:flex-row">
            <Navigation items={items} waiting={waiting} />
            <main ref={area} className="min-h-0 min-w-0 flex-1 overflow-y-auto">
              {loading ? (
                <div className="flex flex-col gap-4 p-4">
                  <Skeleton className="h-8 w-40" />
                  <Skeleton className="h-28" />
                  <Skeleton className="h-28" />
                </div>
              ) : (
                <Outlet />
              )}
            </main>
          </div>
        </LibraryScanProvider>
      </ToastProvider>
    </BackLinkContext.Provider>
  );
}

export default function App() {
  const t = useT();
  const { kind, authError } = useSurroundings();
  const [asSomebodyElse, setAsSomebodyElse] = useState(false);
  const me = useMe();
  // the user's theme (light / dark / as on the device) once the settings arrive
  useAppliedTheme();

  if (kind === 'browser' && (authError === 'unauthorized' || asSomebodyElse)) {
    return (
      <Frame>
        <SignInPage />
      </Frame>
    );
  }
  if (authError === 'forbidden') {
    return (
      <Frame>
        <FullState
          icon={LockKeyhole}
          title={t('problem-user_not_allowed')}
          action={
            kind === 'browser' ? (
              <Button onClick={() => setAsSomebodyElse(true)}>{t('sign-in-button')}</Button>
            ) : null
          }
        />
      </Frame>
    );
  }
  if (authError === 'unauthorized') {
    return (
      <Frame>
        <FullState icon={Send} title={t('error-session-expired')} />
      </Frame>
    );
  }
  // the backend itself is away, not one of the things it reads
  if (me.isError && me.error instanceof ApiError && me.error.textId) {
    return (
      <Frame>
        <FullState
          icon={CloudOff}
          title={t(me.error.textId)}
          action={
            <Button variant="primary" loading={me.isFetching} onClick={() => me.refetch()}>
              {t('retry')}
            </Button>
          }
        />
      </Frame>
    );
  }
  return (
    <LiveUpdatesProvider>
      <Frame>
        <Shell loading={me.isPending} />
      </Frame>
    </LiveUpdatesProvider>
  );
}
