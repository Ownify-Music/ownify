import { Puzzle } from 'lucide-react';
import { useState } from 'react';
import { createPortal } from 'react-dom';
import { useNavigate } from 'react-router-dom';
import type {
  ExtensionJob,
  RemoteAction,
  RemoteExtension,
  RemoteTarget,
  RemoteTargetKind,
} from '../api/types';
import { ownsPath } from '../extensions/paths';
import { extensionRoutes } from '../extensions';
import { useExtensionJob } from '../hooks/useExtensionJob';
import { useInvalidate } from '../hooks/useInvalidate';
import { useRemoteExtensions } from '../hooks/useRemoteExtensions';
import { useProblemText } from '../i18n/problems';
import { useErrorText } from '../i18n/useErrorText';
import { useT } from '../i18n/useT';
import { useToast } from '../providers/ToastProvider';
import Button from './Button';
import { extensionIcon } from './extensionIcons';
import ProgressBar from './ProgressBar';
import Sheet from './Sheet';

/** A longer text is read in a sheet, not in a toast. */
const TOAST_LENGTH = 160;

interface Offer {
  extension: RemoteExtension;
  action: RemoteAction;
}

/** What the modules' containers can do with things of this kind. */
export function useOffers(kind: RemoteTargetKind): Offer[] {
  return useRemoteExtensions().flatMap((extension) =>
    extension.actions
      .filter((action) => action.targets.includes(kind))
      .map((action) => ({ extension, action })),
  );
}

/**
 * The actions of the modules' containers for one thing: the only one as a
 * button, several behind a button that opens a sheet.
 */
export default function RemoteActions({
  target,
  size,
}: {
  target: RemoteTarget;
  size?: 'sm' | 'md';
}) {
  const t = useT();
  const [open, setOpen] = useState(false);
  // where the open sheet shows the buttons
  const [sheet, setSheet] = useState<HTMLElement | null>(null);
  const [reading, setReading] = useState<{ title: string; text: string } | null>(null);
  const offers = useOffers(target.kind);
  if (offers.length === 0) return null;
  const several = offers.length > 1;
  // on the page itself: a job goes on after the sheet is closed
  const actions = offers.map((offer) => (
    <Action
      key={`${offer.extension.name}/${offer.action.id}/${target.id}`}
      offer={offer}
      target={target}
      size={size}
      place={several ? sheet : undefined}
      onText={(text) => {
        setOpen(false);
        setReading({ title: offer.action.label, text });
      }}
    />
  ));
  return (
    <>
      {actions}
      {several ? (
        <>
          <Button size={size} icon={Puzzle} onClick={() => setOpen(true)}>
            {t('remote-actions-button')}
          </Button>
          <Sheet
            open={open}
            title={t('remote-actions-button')}
            onClose={() => setOpen(false)}
          >
            <div ref={setSheet} className="flex flex-col gap-2 pb-1" />
          </Sheet>
        </>
      ) : null}
      <Sheet
        open={reading !== null}
        title={reading?.title ?? ''}
        onClose={() => setReading(null)}
      >
        <p dir="auto" className="text-body break-words whitespace-pre-line text-ink">
          {reading?.text}
        </p>
      </Sheet>
    </>
  );
}

/** An action's button, and what comes of it; shown or not, it tells the end. */
function Action({
  offer: { extension, action },
  target,
  size,
  place,
  onText,
}: {
  offer: Offer;
  target: RemoteTarget;
  size?: 'sm' | 'md';
  /** The sheet to show it in, `null` while that is closed; without: here. */
  place: HTMLElement | null | undefined;
  onText: (text: string) => void;
}) {
  const t = useT();
  const toast = useToast();
  const navigate = useNavigate();
  const invalidate = useInvalidate();
  const errorText = useErrorText();
  const problemText = useProblemText();

  const tell = (job: ExtensionJob) => {
    // it may have changed what the pages of the library show
    invalidate([['track'], ['album']]);
    const path = job.open_path;
    if (path && ownsPath(extensionRoutes(), job.extension, path)) {
      navigate(path);
      return;
    }
    const text =
      job.message ??
      (job.state === 'failed'
        ? problemText({ code: job.error_code })
        : t('remote-done', { action: action.label }));
    if (text.length > TOAST_LENGTH) onText(text);
    else toast(text);
  };
  const { job, isRunning, start } = useExtensionJob(extension.name, action.id, {
    target,
    onEnd: tell,
  });
  const progress = isRunning && job?.state === 'running' ? job : null;
  const wide = place !== undefined;
  if (place === null) return null;

  const view = (
    <div className={`flex min-w-0 max-w-full flex-col gap-1.5 ${wide ? 'w-full' : ''}`}>
      <Button
        size={size}
        icon={extensionIcon(action.icon)}
        loading={isRunning}
        onClick={() =>
          start({}, { onError: (error) => toast(errorText(error)) })
        }
        className={wide ? 'w-full' : ''}
      >
        <bdi>{action.label}</bdi>
      </Button>
      {progress?.note ? (
        <p dir="auto" className="text-caption text-muted">
          {progress.note}
        </p>
      ) : null}
      {progress && progress.progress !== null ? (
        <ProgressBar percent={progress.progress} label={action.label} />
      ) : null}
    </div>
  );
  return place ? createPortal(view, place) : view;
}
