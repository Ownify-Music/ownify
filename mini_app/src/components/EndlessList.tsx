import { useEffect, useRef } from 'react';
import { useT } from '../i18n/useT';
import Button from './Button';

interface EndlessListProps {
  hasMore: boolean;
  loading: boolean;
  /** The last page failed: it is not asked for again by itself. */
  failed?: boolean;
  onMore: () => void;
}

/**
 * The end of a list that has more pages: the next one loads when the end comes
 * near; the button does the same for a keyboard or a screen reader.
 */
export default function EndlessList({
  hasMore,
  loading,
  failed = false,
  onMore,
}: EndlessListProps) {
  const t = useT();
  const end = useRef<HTMLDivElement>(null);
  const more = useRef(onMore);
  more.current = onMore;

  useEffect(() => {
    const element = end.current;
    if (!element || !hasMore || loading || failed) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) more.current();
      },
      { root: element.closest('main'), rootMargin: '400px' },
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, [hasMore, loading, failed]);

  if (!hasMore) return null;
  return (
    <div ref={end} className="flex justify-center py-2">
      <Button loading={loading} onClick={onMore}>
        {t(failed ? 'retry' : 'load-more-button')}
      </Button>
    </div>
  );
}
