import { createBrowserRouter, type RouteObject } from 'react-router-dom';
import App from './App';
import HomePage from './features/home/HomePage';
import AlbumsPage from './features/library/AlbumsPage';
import AlbumPage from './features/library/AlbumPage';
import ArtistPage from './features/library/ArtistPage';
import ArtistsPage from './features/library/ArtistsPage';
import InboxPage from './features/library/InboxPage';
import SilencePage from './features/library/SilencePage';
import SingPage from './features/track/SingPage';
import TrackPage from './features/track/TrackPage';
import DoctorPage from './features/doctor/DoctorPage';
import SearchPage from './features/search/SearchPage';
import QueuePage from './features/queue/QueuePage';
import EveryonePage from './features/queue/EveryonePage';
import HistoryPage from './features/queue/HistoryPage';
import NotFoundPage from './components/NotFoundPage';
import DevicesPage from './features/settings/DevicesPage';
import GlossaryPage from './features/settings/GlossaryPage';
import PeoplePage from './features/settings/PeoplePage';
import ServerSettingsPage from './features/settings/ServerSettingsPage';
import SettingsPage from './features/settings/SettingsPage';
import { extensionRoutes } from './extensions';

// every component in every state, for developers: not part of a real build
const devRoutes: RouteObject[] = import.meta.env.DEV
  ? [
      {
        path: 'dev/components',
        HydrateFallback: () => null,
        lazy: async () => ({ Component: (await import('./dev/ComponentsPage')).default }),
      },
    ]
  : [];

export const router = createBrowserRouter([
  {
    path: '/',
    element: <App />,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'library', element: <AlbumsPage /> },
      { path: 'library/artists', element: <ArtistsPage /> },
      { path: 'library/import', element: <InboxPage /> },
      { path: 'library/silence', element: <SilencePage /> },
      { path: 'library/album/:id', element: <AlbumPage /> },
      { path: 'library/album/:albumId/track/:trackId', element: <TrackPage /> },
      { path: 'library/album/:albumId/track/:trackId/sing', element: <SingPage /> },
      { path: 'library/artist/:id', element: <ArtistPage /> },
      { path: 'search', element: <SearchPage /> },
      { path: 'queue/everyone', element: <EveryonePage /> },
      { path: 'queue/history', element: <HistoryPage /> },
      { path: 'queue/:requestId?', element: <QueuePage /> },
      { path: 'settings', element: <SettingsPage /> },
      { path: 'settings/devices', element: <DevicesPage /> },
      { path: 'settings/glossary', element: <GlossaryPage /> },
      { path: 'settings/people', element: <PeoplePage /> },
      { path: 'settings/server', element: <ServerSettingsPage /> },
      { path: 'doctor', element: <DoctorPage /> },
      ...extensionRoutes(),
      ...devRoutes,
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]);
