import Page from '../../components/Page';
import QueryError from '../../components/QueryError';
import { Skeleton } from '../../components/Skeleton';
import Slot from '../../components/Slot';
import { useSaveSettings, useSettings } from '../../hooks/useUserSettings';
import { useT } from '../../i18n/useT';
import AboutGroup from './AboutGroup';
import AdministrationGroup from './AdministrationGroup';
import InterfaceGroup from './InterfaceGroup';
import LyricsGroup from './LyricsGroup';
import NotificationsGroup from './NotificationsGroup';
import RemoteGroups from './RemoteGroups';
import StorageGroup from './StorageGroup';
import UsageGroup from './UsageGroup';

/** Every change is saved at once; the server's answer is what shows. */
export default function SettingsPage() {
  const t = useT();
  const settings = useSettings();
  const save = useSaveSettings();

  return (
    <Page title={t('nav-settings')} width="text">
      {settings.isPending ? (
        <>
          <Skeleton className="h-48" />
          <Skeleton className="h-80" />
        </>
      ) : settings.isError ? (
        <QueryError query={settings} />
      ) : (
        <>
          <InterfaceGroup settings={settings.data} save={save} />
          <LyricsGroup settings={settings.data} save={save} />
          <NotificationsGroup settings={settings.data} save={save} />
          <Slot name="settings.sections" />
          <StorageGroup />
          <UsageGroup />
          <RemoteGroups />
          <AdministrationGroup />
        </>
      )}
      <AboutGroup />
    </Page>
  );
}
