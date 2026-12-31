import { useMutation, useQuery } from '@tanstack/react-query';
import { tmaDelete, tmaGet, tmaPost } from '../../api/client';
import type { Device, DeviceCode } from '../../api/types';
import { useInvalidate } from '../../hooks/useInvalidate';
import { useErrorText } from '../../i18n/useErrorText';
import { useToast } from '../../providers/ToastProvider';

const DEVICES = ['devices'];
const WAITING_POLL_MS = 3_000;

/** Where the person is signed in; read often while a code waits to be used. */
export function useDevices(waiting: boolean) {
  return useQuery({
    queryKey: DEVICES,
    queryFn: () => tmaGet<{ items: Device[] }>('/devices'),
    refetchInterval: waiting ? WAITING_POLL_MS : false,
    retry: false,
  });
}

export function useNewCode(onDone: (code: DeviceCode) => void) {
  const toast = useToast();
  const errorText = useErrorText();
  return useMutation({
    mutationFn: () => tmaPost<DeviceCode>('/devices/codes', {}),
    onSuccess: onDone,
    onError: (error) => toast(errorText(error)),
  });
}

export function useEndDevice(onDone: () => void) {
  const invalidate = useInvalidate();
  const toast = useToast();
  const errorText = useErrorText();
  return useMutation({
    mutationFn: (id: string) => tmaDelete(`/devices/${id}`),
    onSuccess: onDone,
    onError: (error) => toast(errorText(error)),
    onSettled: () => invalidate([DEVICES]),
  });
}
