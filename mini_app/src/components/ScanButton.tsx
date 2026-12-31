import { FolderSearch } from 'lucide-react';
import { useLibraryScan } from '../hooks/useLibraryScan';
import { useT } from '../i18n/useT';
import Button from './Button';

/** "Scan library": new folders of the library become albums with lyrics. */
export default function ScanButton({ primary = false }: { primary?: boolean }) {
  const t = useT();
  const scan = useLibraryScan();
  return (
    <Button
      variant={primary ? 'primary' : 'secondary'}
      size={primary ? 'md' : 'sm'}
      icon={FolderSearch}
      loading={scan.running}
      onClick={scan.start}
    >
      {t(scan.running ? 'scan-running-button' : 'scan-button')}
    </Button>
  );
}
