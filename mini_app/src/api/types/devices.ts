export type DeviceKind = 'browser' | 'program' | 'android';

/** Where a person is signed in outside Telegram (`GET /tma/devices`). */
export interface Device {
  id: string;
  name: string;
  kind: DeviceKind;
  created_at: string;
  last_seen_at: string;
  last_address: string | null;
  /** The one that asks. */
  current: boolean;
}

/** `POST /tma/devices/codes`: typed on the new device. */
export interface DeviceCode {
  code: string;
  expires_at: string;
}
