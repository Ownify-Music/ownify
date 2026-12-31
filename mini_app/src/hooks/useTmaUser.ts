import { useSurroundings } from '../providers/SurroundingsProvider';
import { useMe } from './useMe';

/** Who uses the app: in Telegram known before the server answers. */
export function useTmaUser() {
  const { user } = useSurroundings();
  const me = useMe();
  return user ?? me.data?.user ?? null;
}
