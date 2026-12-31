import { Library, RotateCcw, Share2 } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { commonFormat, fileFormat } from '../../api/fileFormat';
import { albumPath, requestPath } from '../../api/paths';
import { useRequestTitle } from '../../api/requestTitle';
import type { RequestDetail } from '../../api/types';
import Button from '../../components/Button';
import Cover from '../../components/Cover';
import FileChips from '../../components/FileChips';
import LyricsActions from '../../components/LyricsActions';
import Notice from '../../components/Notice';
import Page from '../../components/Page';
import ProgressBar from '../../components/ProgressBar';
import QueryError from '../../components/QueryError';
import RemoteActions from '../../components/RemoteActions';
import { RowsSkeleton, Skeleton } from '../../components/Skeleton';
import ShareSheet from '../../components/ShareSheet';
import Slot from '../../components/Slot';
import StatusChip, { useStatusLabel } from '../../components/StatusChip';
import StepTracker from '../../components/StepTracker';
import TrackRow, { TrackList } from '../../components/TrackRow';
import { extensionStatuses, extensionSteps } from '../../extensions';
import { useShareLink } from '../../hooks/shareLink';
import { useQueue } from '../../hooks/useQueue';
import { useFormat } from '../../i18n/format';
import { useProblemText } from '../../i18n/problems';
import { useT } from '../../i18n/useT';
import { isFinal, QUEUE_POLL_MS, useRequest, useRetry } from './hooks';
import { requestIcon } from './RequestRow';
import { requestProgress } from './steps';
import TrackDetails from './TrackDetails';

/** What was asked for, in a word. */
function kindOf(data: RequestDetail): string {
  if (data.source_type === 'library') return 'request-kind-scan';
  if (data.request_type === 'playlist') return 'request-kind-playlist';
  return data.request_type === 'track' ? 'request-kind-track' : 'request-kind-album';
}

function RequestHeader({ data }: { data: RequestDetail }) {
  const t = useT();
  const format = useFormat();
  const title = useRequestTitle();
  return (
    <header className="flex items-start gap-4">
      <div className="w-24 shrink-0 @medium:w-33">
        <Cover
          slot="rail"
          id={data.cover_art_id}
          alt=""
          icon={requestIcon(data.request_type)}
        />
      </div>
      <div className="flex min-w-0 flex-1 flex-col items-start gap-1.5">
        <StatusChip status={data.status} />
        <h1 className="max-w-full text-section text-balance break-words text-ink @medium:text-title">
          <bdi>{title(data)}</bdi>
        </h1>
        <p className="text-small text-muted">
          {t(kindOf(data))} · {format.relativeTime(data.created_at)}
        </p>
      </div>
    </header>
  );
}

function RequestSteps({ data }: { data: RequestDetail }) {
  const label = useStatusLabel();
  const title = useRequestTitle();
  // the percentage comes with the queue, not with the request
  const queue = useQueue(QUEUE_POLL_MS);
  const percent = queue.data?.items.find(
    (item) => item.request_id === data.request_id,
  )?.percent;
  const progress = requestProgress(data, extensionSteps(), extensionStatuses());
  if (!progress) return null;
  return (
    <div className="flex flex-col gap-3">
      <StepTracker steps={progress.steps.map(label)} current={progress.current} />
      {percent != null && !isFinal(data.status) ? (
        <ProgressBar percent={percent} label={title(data)} />
      ) : null}
    </div>
  );
}

function RequestActions({ data }: { data: RequestDetail }) {
  const t = useT();
  const navigate = useNavigate();
  const retry = useRetry((id) =>
    navigate(requestPath(id), { replace: true }),
  );
  const { album_id: albumId, tracks } = data;
  const title = useRequestTitle()(data);
  const link = useShareLink(`req_${data.request_id}`);
  const [sharing, setSharing] = useState(false);
  return (
    <div className="flex flex-wrap items-start gap-2 empty:hidden">
      {data.can_retry ? (
        <Button
          variant="primary"
          icon={RotateCcw}
          loading={retry.isPending}
          onClick={() => retry.mutate(data.request_id)}
        >
          {t('retry')}
        </Button>
      ) : null}
      {albumId ? (
        <Button
          icon={Library}
          onClick={() => navigate(albumPath(albumId))}
        >
          {t('request-open-album-button')}
        </Button>
      ) : null}
      {tracks.length > 0 ? (
        <LyricsActions
          requestId={data.request_id}
          untranslated={data.untranslated_tracks}
          tracks={data.tracks.length}
          busy={!isFinal(data.status)}
        />
      ) : null}
      {link && albumId && isFinal(data.status) && data.request_type !== 'playlist' ? (
        <>
          <Button icon={Share2} onClick={() => setSharing(true)}>
            {t('share-button')}
          </Button>
          <ShareSheet
            link={link}
            title={title}
            open={sharing}
            onClose={() => setSharing(false)}
          />
        </>
      ) : null}
      {albumId && isFinal(data.status) ? (
        <RemoteActions target={{ kind: 'request', id: data.request_id }} />
      ) : null}
    </div>
  );
}

export default function RequestDetailPage({ requestId }: { requestId: string }) {
  const t = useT();
  const problemText = useProblemText();
  const request = useRequest(requestId);

  if (request.isError && !request.data) {
    return (
      <Page pane>
        <QueryError query={request} />
      </Page>
    );
  }
  if (!request.data) {
    return (
      <Page pane>
        <div className="flex items-start gap-4">
          <Skeleton className="size-24 @medium:size-33" />
          <div className="flex flex-1 flex-col gap-2">
            <Skeleton className="h-6 w-28" />
            <Skeleton className="h-7 w-4/5" />
          </div>
        </div>
        <RowsSkeleton />
      </Page>
    );
  }

  const { data } = request;
  const usualFormat = commonFormat(data.tracks.map(fileFormat));
  return (
    <Page pane>
      <RequestHeader data={data} />
      {data.error_code || data.error ? (
        <Notice tone="bad">
          {problemText({
            code: data.error_code,
            params: data.error_params,
            detail: data.error,
          })}
        </Notice>
      ) : null}
      {data.deleted_at ? <Notice tone="idle">{t('deletion-mark')}</Notice> : null}
      <RequestSteps data={data} />
      <Slot name="request.detail" request={data} />
      <FileChips
        format={data.audio_quality}
        lossy={data.lossy}
        gapless={data.gapless_verified === null ? null : data.gapless_verified === 1}
      />
      <RequestActions data={data} />
      {data.tracks.length > 0 ? (
        <TrackList tracks={data.tracks} discOf={(track) => track.disc_number}>
          {(track) => {
            const format = fileFormat(track);
            return (
              <TrackRow
                key={`${track.disc_number}-${track.track_number}-${track.title}`}
                number={track.track_number}
                title={track.title}
                format={format === usualFormat ? null : format}
                notRequested={!track.wanted}
                lyrics={{
                  status: track.lyrics_status,
                  synced: track.lyrics_kind === null ? null : track.lyrics_kind === 'synced',
                  language: track.source_language,
                }}
                details={
                  <TrackDetails
                    requestId={data.request_id}
                    track={track}
                    busy={!isFinal(data.status)}
                  />
                }
              />
            );
          }}
        </TrackList>
      ) : data.request_type === 'playlist' ? (
        <Slot name="request.parts" request={data} />
      ) : isFinal(data.status) ? null : (
        <p className="text-small text-muted">{t('request-no-tracks')}</p>
      )}
    </Page>
  );
}
