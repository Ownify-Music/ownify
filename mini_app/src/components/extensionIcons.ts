import {
  ChartNoAxesColumn,
  Headphones,
  Mic,
  Puzzle,
  Radar,
  RefreshCw,
  Scissors,
  Send,
  Sparkles,
  WandSparkles,
  type LucideIcon,
} from 'lucide-react';

/** The icons a container may name for its actions (`remote-extension.json`). */
const EXTENSION_ICONS: Record<string, LucideIcon> = {
  puzzle: Puzzle,
  radar: Radar,
  mic: Mic,
  sparkles: Sparkles,
  scissors: Scissors,
  wand: WandSparkles,
  headphones: Headphones,
  chart: ChartNoAxesColumn,
  refresh: RefreshCw,
  send: Send,
};

export const extensionIcon = (name: string): LucideIcon =>
  EXTENSION_ICONS[name] ?? Puzzle;
