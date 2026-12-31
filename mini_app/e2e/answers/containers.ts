import { ago } from './samples';
import type { Situation } from './situation';

const remote = {
  name: 'demo',
  title: 'Donaudampfschifffahrt & Co',
  settings: [
    {
      key: 'loud',
      type: 'boolean',
      label: 'A switch with a label that is longer than the row',
      value: true,
      default: true,
    },
    {
      key: 'mood',
      type: 'select',
      label: 'Mood',
      value: 'wild',
      default: 'calm',
      options: [
        { value: 'calm', label: 'Calm' },
        { value: 'wild', label: 'As wild as a label may be' },
      ],
    },
    { key: 'count', type: 'number', label: 'Tracks', value: 10, default: 10, min: 5, max: 20, step: 1 },
  ].map((field) => ({ options: [], min: null, max: null, step: null, ...field })),
  actions: ['Similar tracks', 'A label of thirty characters!!'].map((label, index) => ({
    id: `action${index}`,
    label,
    targets: ['track', 'album', 'request'],
    icon: ['radar', 'unknown'][index],
  })),
};

/** An action that says how far it is and never ends. */
export const remoteJob = {
  id: 'job-1',
  extension: 'demo',
  action: 'action0',
  state: 'running',
  progress: 40,
  note: 'Looking at what stands next to it on the shelf',
  message: null,
  data: null,
  open_path: null,
  error_code: null,
  created_at: ago(0),
};

export function containers(wanted: Situation['containers']): object[] {
  if (!wanted) return [];
  return [wanted === 'many' ? remote : { ...remote, actions: remote.actions.slice(0, 1) }];
}
