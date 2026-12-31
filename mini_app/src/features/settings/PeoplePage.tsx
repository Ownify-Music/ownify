import { UserPlus } from 'lucide-react';
import { useState } from 'react';
import type { NewInvitation, Person } from '../../api/types';
import Button from '../../components/Button';
import Chip from '../../components/Chip';
import ConfirmDialog from '../../components/ConfirmDialog';
import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import RowsCard from '../../components/RowsCard';
import { InfoRow, SettingsGroup } from '../../components/SettingRow';
import ShareLink from '../../components/ShareLink';
import Sheet from '../../components/Sheet';
import { RowsSkeleton } from '../../components/Skeleton';
import { botLink } from '../../hooks/shareLink';
import { useMe } from '../../hooks/useMe';
import { useServerSettings } from '../../hooks/useServerSettings';
import { useFormat } from '../../i18n/format';
import { useT } from '../../i18n/useT';
import { useToast } from '../../providers/ToastProvider';
import LimitSelect, { LIMIT_NAMES, LIMIT_TEXTS } from './LimitSelect';
import {
  useInvitations,
  useInvite,
  usePeople,
  useRemovePerson,
  useRevoke,
  useSetLimits,
} from './people';

function useNameOf(): (person: Person) => string {
  const t = useT();
  return (person) => person.name ?? t('people-unnamed', { id: String(person.id) });
}

/** Who may use the server, and the links that let others in. */
export default function PeoplePage() {
  const t = useT();
  const people = usePeople();
  const [invitation, setInvitation] = useState<NewInvitation | null>(null);
  const invite = useInvite(setInvitation);

  return (
    <Page
      title={t('people-title')}
      width="text"
      actions={
        people.isSuccess ? (
          <Button
            icon={UserPlus}
            variant="primary"
            loading={invite.isPending}
            onClick={() => invite.mutate(undefined)}
          >
            {t('invitation-new-button')}
          </Button>
        ) : null
      }
    >
      {people.isPending ? (
        <RowsSkeleton rows={3} />
      ) : people.isError ? (
        <QueryError query={people} />
      ) : (
        <>
          <PeopleList people={people.data.items} />
          <OpenInvitations />
        </>
      )}
      <InvitationSheet invitation={invitation} onClose={() => setInvitation(null)} />
    </Page>
  );
}

function PeopleList({ people }: { people: Person[] }) {
  const t = useT();
  const format = useFormat();
  const nameOf = useNameOf();
  const toast = useToast();
  const me = useMe();
  const [leaving, setLeaving] = useState<Person | null>(null);
  const [limited, setLimited] = useState<number | null>(null);
  const remove = useRemovePerson(() => {
    if (leaving) toast(t('people-removed', { name: nameOf(leaving) }));
    setLeaving(null);
  });

  const role = (person: Person) => {
    if (person.is_admin) return t('people-admin');
    return person.removable && person.joined_at
      ? t('people-joined', { date: format.date(person.joined_at) })
      : t('people-named');
  };

  /** What was used, next to the limit when there is one. */
  const usedToday = ({ use, limits }: Person) => {
    const share = (used: number, limit: number) =>
      limit > 0
        ? // reads from the left in every language
          `\u2066${format.number(used)} / ${format.number(limit)}\u2069`
        : format.number(used);
    return t('people-use-today', {
      requests: share(use.requests, limits.requests_per_day),
      tokens: share(use.llm_tokens, limits.llm_tokens_per_day),
    });
  };

  return (
    <RowsCard>
      {people.map((person) => (
        <InfoRow
          key={person.id}
          label={
            <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <bdi className="min-w-0 break-words">{nameOf(person)}</bdi>
              {person.id === me.data?.user.id ? <Chip>{t('people-you-chip')}</Chip> : null}
            </span>
          }
          description={
            <>
              {person.username ? (
                <bdi className="block break-all">@{person.username}</bdi>
              ) : null}
              <span className="block">{role(person)}</span>
              {usedToday(person)}
            </>
          }
        >
          <div className="flex flex-wrap gap-2">
            {person.is_admin ? null : (
              <Button size="sm" onClick={() => setLimited(person.id)}>
                {t('people-limits-button')}
              </Button>
            )}
            {person.removable ? (
              <Button size="sm" onClick={() => setLeaving(person)}>
                {t('people-remove-button')}
              </Button>
            ) : null}
          </div>
        </InfoRow>
      ))}
      <LimitsSheet
        person={people.find((person) => person.id === limited) ?? null}
        name={nameOf}
        onClose={() => setLimited(null)}
      />
      <ConfirmDialog
        open={leaving !== null}
        title={t('people-remove-title', { name: leaving ? nameOf(leaving) : '' })}
        confirm={t('people-remove-button')}
        danger
        pending={remove.isPending}
        onConfirm={() => leaving && remove.mutate(leaving.id)}
        onClose={() => setLeaving(null)}
      >
        <p className="text-small text-muted">{t('people-remove-hint')}</p>
      </ConfirmDialog>
    </RowsCard>
  );
}

function LimitsSheet({
  person,
  name,
  onClose,
}: {
  person: Person | null;
  name: (person: Person) => string;
  onClose: () => void;
}) {
  const t = useT();
  const server = useServerSettings();
  const setLimits = useSetLimits();
  return (
    <Sheet
      open={person !== null}
      title={t('people-limits-title', { name: person ? name(person) : '' })}
      onClose={onClose}
    >
      {person && server.data ? (
        <div className="divide-y divide-line">
          {LIMIT_NAMES.map((limit) => {
            const { title, hint } = LIMIT_TEXTS[limit];
            return (
              <InfoRow key={limit} label={t(title)} description={hint ? t(hint) : null}>
                <LimitSelect
                  name={limit}
                  value={person.own_limits[limit]}
                  ofServer={server.data.values[`user_max_${limit}`]}
                  onChange={(value) =>
                    setLimits.mutate({ id: person.id, limits: { [limit]: value } })
                  }
                />
              </InfoRow>
            );
          })}
        </div>
      ) : server.isError ? (
        <QueryError query={server} />
      ) : (
        <RowsSkeleton rows={LIMIT_NAMES.length} />
      )}
    </Sheet>
  );
}

function OpenInvitations() {
  const t = useT();
  const format = useFormat();
  const toast = useToast();
  const invitations = useInvitations();
  const revoke = useRevoke(() => toast(t('invitation-revoked-toast')));
  const items = invitations.data?.items ?? [];
  if (items.length === 0) return null;
  return (
    <SettingsGroup title={t('invitations-open')}>
      {items.map((item) => {
        const date = format.date(item.created_at);
        return (
          <InfoRow
            key={item.id}
            label={t('invitation-until', { date: format.date(item.expires_at) })}
            description={
              item.created_by
                ? t('invitation-made-by', { name: item.created_by, date })
                : t('invitation-made', { date })
            }
          >
            <Button
              size="sm"
              loading={revoke.isPending && revoke.variables === item.id}
              onClick={() => revoke.mutate(item.id)}
            >
              {t('revoke-button')}
            </Button>
          </InfoRow>
        );
      })}
    </SettingsGroup>
  );
}

function InvitationSheet({
  invitation,
  onClose,
}: {
  invitation: NewInvitation | null;
  onClose: () => void;
}) {
  const t = useT();
  const format = useFormat();
  const me = useMe();
  const bot = me.data?.bot_username;
  return (
    <Sheet open={invitation !== null} title={t('invitation-title')} onClose={onClose}>
      {invitation ? (
        <div className="flex flex-col gap-3">
          {bot ? (
            <ShareLink
              url={botLink(bot, `inv_${invitation.token}`)}
              text={t('invitation-share')}
            />
          ) : (
            <p className="text-body text-warn">{t('link-no-bot')}</p>
          )}
          <p className="text-small text-muted">
            {t('invitation-hint', { date: format.date(invitation.expires_at) })}
          </p>
        </div>
      ) : null}
    </Sheet>
  );
}
