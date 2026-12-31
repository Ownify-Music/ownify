import type { ReactNode } from 'react';
import { useT } from '../i18n/useT';
import Chip from './Chip';

interface FileChipsProps {
  /** The lowest format of the files, "FLAC 24/96". */
  format: string | null;
  lossy: boolean;
  /** Whether the album plays without pauses; null when not checked. */
  gapless: boolean | null;
  /** Stands in the middle while the page is narrow. */
  centered?: boolean;
  children?: ReactNode;
}

/** What the files of an album are. */
export default function FileChips({
  format,
  lossy,
  gapless,
  centered = false,
  children,
}: FileChipsProps) {
  const t = useT();
  return (
    <div
      className={`flex flex-wrap gap-1.5 empty:hidden ${
        centered ? 'justify-center @medium:justify-start' : ''
      }`}
    >
      {format ? (
        <Chip tone={lossy ? 'warn' : 'ok'}>{format}</Chip>
      ) : null}
      {lossy ? <Chip tone="warn">{t('cover-lossy')}</Chip> : null}
      {gapless === null ? null : (
        <Chip>{t(gapless ? 'album-gapless' : 'album-not-continuous')}</Chip>
      )}
      {children}
    </div>
  );
}
