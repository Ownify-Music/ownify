import type { StatusCaption } from '../../extensions/types';

const FIRST = 'queued';
const LAST = ['importing', 'processing_lyrics', 'completed'];
/** Statuses of the core that are no stage themselves. */
const STEP_OF: Record<string, string> = {
  imported: 'importing',
  completed_partial: 'completed',
};

export interface Progress {
  /** Statuses that are the stages, in order. */
  steps: string[];
  /** The stage that runs; `steps.length` when all are done. */
  current: number;
}

/**
 * The stages of a request and where it is; `null` when it stopped or its
 * status is unknown. Files found by a library scan need none of the stages the
 * extensions add.
 */
export function requestProgress(
  request: { status: string; source_type: string },
  extensionSteps: string[],
  statuses: Record<string, StatusCaption>,
): Progress | null {
  const { status, source_type: source } = request;
  const steps = [FIRST, ...(source === 'library' ? [] : extensionSteps), ...LAST];
  const step = STEP_OF[status] ?? statuses[status]?.step ?? status;
  const index = steps.indexOf(step);
  if (index < 0) return null;
  return { steps, current: step === 'completed' ? steps.length : index };
}
