import { Copy } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import type { DeviceCode } from '../../api/types';
import Button from '../../components/Button';
import Sheet from '../../components/Sheet';
import { useCopy } from '../../hooks/useCopy';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';

function useTimeLeft(until: string | undefined): number {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    if (!until) return;
    setNow(Date.now());
    const timer = window.setInterval(() => setNow(Date.now()), 1_000);
    return () => window.clearInterval(timer);
  }, [until]);
  return until ? Date.parse(until) - now : 0;
}

/** The code to type on a new device, while it is good for something. */
export default function DeviceCodeSheet({
  code,
  renewing,
  onRenew,
  onClose,
}: {
  code: DeviceCode | null;
  renewing: boolean;
  onRenew: () => void;
  onClose: () => void;
}) {
  const t = useT();
  const format = useFormat();
  const box = useRef<HTMLParagraphElement>(null);
  const copy = useCopy(box);
  const left = useTimeLeft(code?.expires_at);

  return (
    <Sheet open={code !== null} title={t('device-add-button')} onClose={onClose}>
      {code === null ? null : left <= 0 ? (
        <div className="flex flex-col items-start gap-3">
          <p className="text-body text-ink">{t('device-code-expired')}</p>
          <Button variant="primary" loading={renewing} onClick={onRenew}>
            {t('device-code-new-button')}
          </Button>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          <p
            ref={box}
            dir="ltr"
            className="rounded-control border border-line bg-surface-2 px-3 py-4 text-center font-mono text-[28px] leading-none font-semibold tracking-wider text-ink select-all"
          >
            {code.code}
          </p>
          <p className="text-center text-small text-muted tabular-nums">
            {t('device-code-left', { time: format.duration(left) })}
          </p>
          <Button
            icon={Copy}
            onClick={() => void copy(code.code, t('device-code-copied'))}
          >
            {t('device-code-copy-button')}
          </Button>
          <p dir="ltr" className="text-center text-body font-[560] break-all text-ink">
            {window.location.origin}
          </p>
          <p className="text-small text-muted">{t('device-code-hint')}</p>
        </div>
      )}
    </Sheet>
  );
}
