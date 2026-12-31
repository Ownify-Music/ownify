import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react';

const SHOWN_MS = 3200;
// a longer sentence stays longer: about 15 characters are read in a second
const MS_PER_CHARACTER = 65;

const ToastContext = createContext<(text: string) => void>(() => undefined);

/** `const toast = useToast(); toast(t('request-retried'))`: one short confirmation. */
export function useToast(): (text: string) => void {
  return useContext(ToastContext);
}

/** Shows one toast at a time above the page; a new one replaces it. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<{ text: string; id: number } | null>(null);
  const show = useCallback((text: string) => setToast({ text, id: Date.now() }), []);

  useEffect(() => {
    if (!toast) return;
    const shown = Math.max(SHOWN_MS, toast.text.length * MS_PER_CHARACTER);
    const timer = window.setTimeout(() => setToast(null), shown);
    return () => window.clearTimeout(timer);
  }, [toast]);

  return (
    <ToastContext.Provider value={show}>
      {children}
      {/* the area lets taps through to the page; only the toast takes them */}
      <div
        role="status"
        className="pointer-events-none absolute inset-x-4 bottom-[calc(var(--inset-bottom)+76px)] z-20 flex justify-center @medium:bottom-6"
      >
        {toast ? (
          <p
            key={toast.id}
            className="pointer-events-auto max-w-105 animate-rise rounded-control bg-ink px-4 py-3 text-small text-bg shadow-floating"
          >
            {toast.text}
          </p>
        ) : null}
      </div>
    </ToastContext.Provider>
  );
}
