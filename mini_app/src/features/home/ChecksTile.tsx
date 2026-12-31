import Chip from '../../components/Chip';
import { Tile, TileMore } from '../../components/Card';
import { hasProblem, useChecks, useCheckText } from '../../hooks/useChecks';
import { useT } from '../../i18n/useT';

/** For administrators: whether everything works, or the first problem. */
export default function ChecksTile() {
  const t = useT();
  const checkText = useCheckText();
  const checks = useChecks().data;
  if (!checks) return null;
  const first = checks.items.find(hasProblem);
  const problem = first && checkText(first);
  return (
    <Tile to="/doctor">
      <h2 className="text-card-title text-ink">{t('checks-title')}</h2>
      <span className="flex">
        <Chip tone={first ? 'warn' : 'ok'}>
          {first
            ? t('checks-problems', { count: checks.problems })
            : t('checks-all-good')}
        </Chip>
      </span>
      {problem ? (
        <p className="text-small text-muted">
          <bdi className="font-[560] text-ink">{problem.name}</bdi>
          {' — '}
          {problem.state}
        </p>
      ) : null}
      <TileMore>{t('open')}</TileMore>
    </Tile>
  );
}
