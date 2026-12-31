import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { setAuthErrorHandler, setInitDataRaw } from '../api/client';
import type { TmaUser } from '../api/types';
import { isMocked, startSurroundings, type Surroundings } from '../surroundings';
import { hasBackButton } from '../surroundings/backButton';
import {
  telegramInitData,
  telegramLanguage,
  telegramUser,
} from '../surroundings/telegram';
import { startTheme } from './theme';

/** Why the whole app is closed: nobody is known, or not for this user. */
export type AuthProblem = 'unauthorized' | 'forbidden';

export interface SurroundingsContextValue {
  kind: Surroundings;
  /** Known before the server answers; `null` outside Telegram. */
  user: TmaUser | null;
  /** What the user reads there (IETF tags), the most wanted first. */
  languages: readonly string[];
  /** A back button is drawn around the app. */
  ownBackButton: boolean;
  authError: AuthProblem | null;
}

interface Start {
  kind: Surroundings;
  user: TmaUser | null;
  languages: readonly string[];
}

let started: Start | null = null;

/** Once per visit, while rendering: the first queries of the pages need it. */
function start(): Start {
  if (started) return started;
  const kind = startSurroundings();
  startTheme();
  setInitDataRaw(kind === 'telegram' ? telegramInitData() : '');
  const language = telegramLanguage();
  started = {
    kind,
    user: telegramUser(),
    languages: language ? [language] : navigator.languages,
  };
  return started;
}

const SurroundingsContext = createContext<SurroundingsContextValue | null>(null);

/** Where the app runs and who opened it. */
export function SurroundingsProvider({ children }: { children: ReactNode }) {
  const [{ kind, user, languages }] = useState(start);
  const [authError, setAuthError] = useState<AuthProblem | null>(null);

  useEffect(() => {
    setAuthErrorHandler((status) =>
      setAuthError(status === 401 ? 'unauthorized' : 'forbidden'),
    );
    return () => setAuthErrorHandler(null);
  }, []);

  const value = useMemo<SurroundingsContextValue>(
    () => ({
      kind,
      user: authError === 'unauthorized' ? null : user,
      languages,
      ownBackButton: !isMocked() && hasBackButton(),
      authError,
    }),
    [kind, user, languages, authError],
  );

  return (
    <SurroundingsContext.Provider value={value}>{children}</SurroundingsContext.Provider>
  );
}

export function useSurroundings(): SurroundingsContextValue {
  const context = useContext(SurroundingsContext);
  if (!context) {
    throw new Error('useSurroundings must be used within SurroundingsProvider');
  }
  return context;
}
