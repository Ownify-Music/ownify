import type { TmaMe } from '../api/types';

/**
 * The band above a development build or a backend in development mode, so it
 * is never mistaken for the real thing. For developers only: not translated.
 */
export default function DevBadge({ me }: { me: TmaMe | undefined }) {
  const parts = [
    import.meta.env.DEV ? 'development build' : null,
    me?.dev_mode ? 'TMA_DEV_MODE' : null,
  ].filter(Boolean);
  if (parts.length === 0) return null;
  if (me) parts.push(`user ${me.user.first_name} (${me.user.id})`);
  return (
    <div
      lang="en"
      dir="ltr"
      data-truncate
      className="h-5 shrink-0 truncate bg-dev px-3 text-center text-micro leading-5 font-semibold text-dev-ink"
    >
      DEV · {parts.join(' · ')}
    </div>
  );
}
