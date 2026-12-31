import { Plus } from 'lucide-react';
import { useEffect, useState } from 'react';
import type { Device, DeviceCode } from '../../api/types';
import Button from '../../components/Button';
import Chip from '../../components/Chip';
import ConfirmDialog from '../../components/ConfirmDialog';
import Notice from '../../components/Notice';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import RowsCard from '../../components/RowsCard';
import { InfoRow } from '../../components/SettingRow';
import { RowsSkeleton } from '../../components/Skeleton';
import { useSignOut } from '../../hooks/useSignOut';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';
import { useSurroundings } from '../../providers/SurroundingsProvider';
import { useToast } from '../../providers/ToastProvider';
import DeviceCodeSheet from './DeviceCodeSheet';
import { useDevices, useEndDevice, useNewCode } from './devices';

interface Waiting {
  code: DeviceCode;
  /** The devices there were before it. */
  known: string[];
}

/** Browsers and programs signed in outside Telegram. */
export default function DevicesPage() {
  const t = useT();
  const toast = useToast();
  const { kind } = useSurroundings();
  const [waiting, setWaiting] = useState<Waiting | null>(null);
  const devices = useDevices(waiting !== null);
  const items = devices.data?.items;
  const newCode = useNewCode((code) =>
    setWaiting({ code, known: (items ?? []).map((device) => device.id) }),
  );

  // the code was used: the new device is in the list
  const added = waiting && items?.find((device) => !waiting.known.includes(device.id));
  useEffect(() => {
    if (!added) return;
    setWaiting(null);
    toast(t('device-added', { name: added.name }));
  }, [added, t, toast]);

  return (
    <Page
      title={t('devices-title')}
      width="text"
      actions={
        kind === 'telegram' && devices.isSuccess ? (
          <Button
            icon={Plus}
            variant="primary"
            loading={newCode.isPending}
            onClick={() => newCode.mutate()}
          >
            {t('device-add-button')}
          </Button>
        ) : null
      }
    >
      {devices.isPending ? (
        <RowsSkeleton rows={2} />
      ) : devices.isError ? (
        <QueryError query={devices} />
      ) : devices.data.items.length === 0 ? (
        <p className="text-body text-muted">{t('devices-none')}</p>
      ) : (
        <>
          <p className="text-small text-muted">{t('devices-hint')}</p>
          <DeviceList devices={devices.data.items} />
        </>
      )}
      {kind === 'browser' ? (
        <Notice tone="info">{t('device-add-in-telegram')}</Notice>
      ) : null}
      <DeviceCodeSheet
        code={waiting?.code ?? null}
        renewing={newCode.isPending}
        onRenew={() => newCode.mutate()}
        onClose={() => setWaiting(null)}
      />
    </Page>
  );
}

function DeviceList({ devices }: { devices: Device[] }) {
  const t = useT();
  const format = useFormat();
  const toast = useToast();
  const signOut = useSignOut();
  const [ending, setEnding] = useState<Device | null>(null);
  const end = useEndDevice(() => {
    if (ending) toast(t('device-ended', { name: ending.name }));
    setEnding(null);
  });

  return (
    <>
      <RowsCard>
        {devices.map((device) => (
          <InfoRow
            key={device.id}
            label={
              <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
                <bdi className="min-w-0 break-words">{device.name}</bdi>
                {device.current ? <Chip>{t('device-this-chip')}</Chip> : null}
              </span>
            }
            description={
              <>
                <span className="block">
                  {t(`device-kind-${device.kind}`)}
                  {device.last_address ? (
                    <>
                      {' · '}
                      <bdi className="break-all">{device.last_address}</bdi>
                    </>
                  ) : null}
                </span>
                {t('device-last-used', { date: format.date(device.last_seen_at) })}
              </>
            }
          >
            <Button size="sm" onClick={() => setEnding(device)}>
              {t('device-end-button')}
            </Button>
          </InfoRow>
        ))}
      </RowsCard>
      <ConfirmDialog
        open={ending !== null}
        title={t('device-end-question', { name: ending?.name ?? '' })}
        confirm={t('device-end-button')}
        danger
        pending={end.isPending || signOut.isPending}
        onConfirm={() => {
          if (ending?.current) signOut.mutate();
          else if (ending) end.mutate(ending.id);
        }}
        onClose={() => setEnding(null)}
      />
    </>
  );
}
