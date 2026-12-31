import { useMutation } from '@tanstack/react-query';
import { useId, useState, type FormEvent } from 'react';
import { tmaPost } from '../../api/client';
import logo from '../../assets/logo.webp';
import Button from '../../components/Button';
import Notice from '../../components/Notice';
import TextField from '../../components/TextField';
import { useErrorText } from '../../i18n/useErrorText';
import { useT } from '../../i18n/useT';
import { describeDevice } from './deviceName';

const CODE_LENGTH_AT_MOST = 32;
const NAME_LENGTH_AT_MOST = 64;

function useThisDevice(): string {
  const t = useT();
  const { browser, system } = describeDevice(
    navigator.userAgent,
    navigator.maxTouchPoints,
    window.ownifyClient?.name,
  );
  if (browser && system) return t('sign-in-device-name', { browser, system });
  return browser ?? system ?? t('device-kind-browser');
}

/**
 * Signing in outside Telegram. It stands in place of the page that was asked
 * for, so the address stays, and that page is there once one is signed in.
 */
export default function SignInPage() {
  const t = useT();
  const errorText = useErrorText();
  const id = useId();
  const thisDevice = useThisDevice();
  const [code, setCode] = useState('');
  const [typedName, setTypedName] = useState<string | null>(null);
  const name = typedName ?? thisDevice;
  const signIn = useMutation({
    mutationFn: () => tmaPost('/sign-in', { code, name, kind: 'browser' }),
    // nothing that was read or refused before is true any more
    onSuccess: () => window.location.reload(),
  });
  const busy = signIn.isPending || signIn.isSuccess;

  const submit = (event?: FormEvent) => {
    event?.preventDefault();
    if (code.trim() && !busy) signIn.mutate();
  };

  return (
    <main className="min-h-0 flex-1 overflow-y-auto">
      <div className="mx-auto flex min-h-full max-w-105 flex-col justify-center gap-5 px-6 py-10">
        <header className="flex flex-col items-center gap-3 text-center">
          <img src={logo} alt="" className="size-16" />
          <h1 className="text-section text-ink">{t('sign-in-title')}</h1>
          <p dir="ltr" className="text-small break-all text-muted">
            {window.location.host}
          </p>
        </header>
        {window.isSecureContext ? (
          <form onSubmit={submit} className="flex flex-col gap-4">
            <p className="text-small text-muted">{t('sign-in-hint')}</p>
            <div className="flex flex-col gap-1">
              <label htmlFor={id} className="text-caption text-muted">
                {t('sign-in-code')}
              </label>
              <input
                id={id}
                dir="ltr"
                value={code}
                maxLength={CODE_LENGTH_AT_MOST}
                placeholder="XXXX-XXXX"
                autoFocus
                autoComplete="one-time-code"
                autoCapitalize="characters"
                autoCorrect="off"
                spellCheck={false}
                aria-invalid={signIn.isError}
                aria-describedby={signIn.isError ? `${id}-error` : undefined}
                onChange={(event) => {
                  setCode(event.target.value);
                  if (signIn.isError) signIn.reset();
                }}
                className="min-h-14 w-full rounded-control border border-line bg-surface px-3 text-center font-mono text-[22px] tracking-wider text-ink uppercase outline-none placeholder:text-faint focus:outline-2 focus:outline-accent aria-invalid:border-bad"
              />
              {signIn.isError ? (
                <p id={`${id}-error`} role="alert" className="text-small text-bad">
                  {errorText(signIn.error)}
                </p>
              ) : null}
            </div>
            <TextField
              label={t('sign-in-device')}
              value={name}
              maxLength={NAME_LENGTH_AT_MOST}
              onChange={setTypedName}
              onEnter={submit}
            />
            <Button
              type="submit"
              variant="primary"
              loading={busy}
              disabled={!code.trim()}
            >
              {t('sign-in-button')}
            </Button>
          </form>
        ) : (
          <Notice tone="warn">{t('problem-insecure_address')}</Notice>
        )}
      </div>
    </main>
  );
}
