/** Radar in the Mini App: its page, the navigation entry and the home tile. */
import { Radar } from 'lucide-react';
import type { OwnifyExtension } from '../types';
import RadarPage from './RadarPage';
import RadarTile from './RadarTile';

const discovery: OwnifyExtension = {
  name: 'discovery',
  routes: [{ path: 'radar', element: <RadarPage /> }],
  nav: [{ to: '/radar', label: 'discovery-title', icon: Radar }],
  homeTiles: [{ key: 'radar', span: 'w3', component: RadarTile }],
};

export default discovery;
