export type RemoteValue = boolean | number | string;

export type RemoteTargetKind = 'track' | 'album' | 'request';

/** What an action is done to: an id of the library or of a request. */
export interface RemoteTarget {
  kind: RemoteTargetKind;
  id: string;
}

/** A setting a container declares, with the user's value. */
export interface RemoteSetting {
  key: string;
  type: 'boolean' | 'select' | 'number';
  label: string;
  value: RemoteValue;
  default: RemoteValue;
  options: { value: string; label: string }[];
  min: number | null;
  max: number | null;
  step: number | null;
}

export interface RemoteAction {
  id: string;
  label: string;
  /** Empty: only the module's own page starts it. */
  targets: RemoteTargetKind[];
  icon: string;
}

/** A container that answers, its texts in the user's language. */
export interface RemoteExtension {
  name: string;
  title: string;
  settings: RemoteSetting[];
  actions: RemoteAction[];
}

/** An action that runs or has ended; `D` is the module's own result. */
export interface ExtensionJob<D = unknown> {
  id: string;
  extension: string;
  action: string;
  state: 'running' | 'done' | 'failed';
  progress: number | null;
  /** What the container is doing. */
  note: string | null;
  /** What it says about the end. */
  message: string | null;
  data: D | null;
  open_path: string | null;
  error_code: string | null;
  created_at: string;
}
