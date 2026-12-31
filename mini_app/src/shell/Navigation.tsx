import { Ellipsis, Stethoscope } from 'lucide-react';
import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import logo from '../assets/logo.webp';
import Icon from '../components/Icon';
import Sheet from '../components/Sheet';
import type { NavItem } from '../extensions/types';
import { useMe } from '../hooks/useMe';
import { useFormat } from '../i18n/format';
import { useT } from '../i18n/useT';
import { isActive, placesInBar } from './places';

const ITEM =
  'relative flex min-h-11 min-w-0 flex-1 flex-col items-center justify-center gap-1 rounded-control py-1.5 text-micro font-medium transition-colors duration-150 ' +
  '@medium:min-h-14 @medium:w-full @medium:flex-none ' +
  '@expanded:min-h-11 @expanded:flex-row @expanded:justify-start @expanded:gap-3 @expanded:px-3 @expanded:text-small';
const ACTIVE = 'text-accent @medium:bg-accent-soft';
const INACTIVE = 'text-muted hover:text-ink @medium:hover:bg-surface-2';

/** The number of requests that wait for an answer. */
function Badge({ count }: { count: number }) {
  const t = useT();
  const format = useFormat();
  return (
    <span
      className="absolute start-1/2 top-0.5 ms-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-warn px-1 text-micro font-semibold text-surface tabular-nums @expanded:static @expanded:ms-auto"
      aria-label={t('nav-queue-waiting', { count })}
    >
      {format.number(count)}
    </span>
  );
}

function Item({
  item,
  active,
  waiting,
  className = '',
}: {
  item: NavItem;
  active: boolean;
  waiting: number;
  className?: string;
}) {
  const t = useT();
  return (
    <Link
      to={item.to}
      aria-current={active ? 'page' : undefined}
      className={`${ITEM} ${active ? ACTIVE : INACTIVE} ${className}`}
    >
      <Icon icon={item.icon} />
      <span className="max-w-full min-w-0 truncate @expanded:text-start @expanded:leading-tight @expanded:whitespace-normal">
        {t(item.label)}
      </span>
      {item.to === '/queue' && waiting > 0 ? <Badge count={waiting} /> : null}
    </Link>
  );
}

/** Where only an administrator goes; it has a place in a wide window alone. */
const FOR_ADMINS: NavItem[] = [
  { to: '/doctor', label: 'checks-title', icon: Stethoscope },
];

/**
 * The navigation: a bar at the bottom of a narrow window, a rail of icons in a
 * medium one, a sidebar with labels in a wide one. What does not fit into the
 * bar is behind "More".
 */
export default function Navigation({
  items,
  waiting,
}: {
  items: NavItem[];
  waiting: number;
}) {
  const t = useT();
  const { pathname } = useLocation();
  const me = useMe();
  const [more, setMore] = useState(false);
  const places = placesInBar(items.length);
  const rest = items.slice(places);
  const restActive = rest.some((item) => isActive(item, pathname));

  return (
    <nav
      aria-label={t('nav-label')}
      className="shrink-0 border-t border-line bg-surface pb-(--inset-bottom) @medium:w-23 @medium:overflow-y-auto @medium:border-e @medium:border-t-0 @expanded:w-58"
    >
      <div className="flex px-1 py-1.5 @medium:flex-col @medium:gap-1 @medium:px-2 @medium:py-3 @expanded:px-3">
        <span
          aria-hidden
          className="hidden items-center justify-center gap-2.5 pt-1 pb-3 font-display text-section text-ink @medium:flex @expanded:justify-start @expanded:px-3"
        >
          <img src={logo} alt="" width={30} height={30} className="size-7.5" />
          <span className="hidden @expanded:inline">Ownify</span>
        </span>
        {items.map((item, index) => (
          <Item
            key={item.to}
            item={item}
            active={isActive(item, pathname)}
            waiting={waiting}
            className={index < places ? '' : 'hidden @medium:flex'}
          />
        ))}
        {me.data?.is_admin
          ? FOR_ADMINS.map((item) => (
              <Item
                key={item.to}
                item={item}
                active={isActive(item, pathname)}
                waiting={0}
                className="hidden @expanded:flex"
              />
            ))
          : null}
        {rest.length > 0 ? (
          <button
            type="button"
            aria-haspopup="dialog"
            onClick={() => setMore(true)}
            className={`${ITEM} ${restActive ? ACTIVE : INACTIVE} @medium:hidden`}
          >
            <Icon icon={Ellipsis} />
            <span className="max-w-full truncate">{t('nav-more')}</span>
          </button>
        ) : null}
      </div>
      <Sheet open={more} title={t('nav-more')} onClose={() => setMore(false)}>
        <div className="flex flex-col gap-1">
          {rest.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              onClick={() => setMore(false)}
              className={`flex min-h-11 items-center gap-3 rounded-control px-3 text-body font-medium ${
                isActive(item, pathname) ? 'bg-accent-soft text-accent' : 'text-ink'
              }`}
            >
              <Icon icon={item.icon} />
              {t(item.label)}
            </Link>
          ))}
        </div>
      </Sheet>
    </nav>
  );
}
