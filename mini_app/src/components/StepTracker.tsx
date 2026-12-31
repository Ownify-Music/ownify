import { useT } from '../i18n/useT';

interface StepTrackerProps {
  /** Labels of the stages, in order. */
  steps: string[];
  /** Index of the stage that runs; `steps.length` when all are done. */
  current: number;
}

/** The stages of a request; a narrow one names only the stage that runs. */
export default function StepTracker({ steps, current }: StepTrackerProps) {
  const t = useT();
  const shown = Math.min(current, steps.length - 1);
  return (
    <div className="@container">
      <ol className="flex gap-1.5">
        {steps.map((step, index) => (
          <li
            key={step}
            aria-current={index === current ? 'step' : undefined}
            className="min-w-0 flex-1"
          >
            <span
              className={`block h-1 rounded-full transition-colors duration-150 ${
                index < current
                  ? 'bg-accent'
                  : index === current
                    ? 'bg-linear-to-r from-accent to-surface-3 rtl:bg-linear-to-l'
                    : 'bg-surface-3'
              }`}
            />
            <span
              className={`mt-1.5 hidden text-caption break-words @[640px]:block ${
                index === current ? 'font-semibold text-ink' : 'text-muted'
              }`}
            >
              {step}
            </span>
          </li>
        ))}
      </ol>
      <p className="mt-1.5 text-caption text-muted @[640px]:hidden">
        {t('step-of', { step: shown + 1, count: steps.length, name: steps[shown] })}
      </p>
    </div>
  );
}
