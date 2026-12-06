import { useEffect, useState, type ReactNode } from 'react'

type State = 'ready' | 'loading' | 'error'
/** Local scenario only: no transport, retry loop or stale result while loading. */
export default function LoadScenario({
  english,
  children,
}: {
  english: boolean
  children: ReactNode
}) {
  const [state, setState] = useState<State>('ready')
  const [attempt, setAttempt] = useState(0)
  const t = (fr: string, en: string) => (english ? en : fr)
  useEffect(() => {
    if (state !== 'loading') return
    const timer = window.setTimeout(() => setState('ready'), 600)
    return () => window.clearTimeout(timer)
  }, [state, attempt])
  const button = 'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm'
  return (
    <>
      <fieldset className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-700 p-4">
        <legend className="px-2 text-sm">
          {t('Scénario de lecture local', 'Local read scenario')}
        </legend>
        <p className="w-full text-sm text-slate-400">
          {t(
            'Simulation sans requête : résultat masqué pendant le chargement ou l’échec. Réessayer réussit après 0,6 s ; aucune relance automatique.',
            'No-request simulation: results hidden while loading or failed. Retry succeeds after 0.6 s; no automatic retries.',
          )}
        </p>
        <button className={button} onClick={() => setState('error')}>
          {t('Simuler un échec de lecture', 'Simulate a read failure')}
        </button>
        <button
          className={button}
          disabled={state === 'loading'}
          onClick={() => {
            setAttempt((n) => n + 1)
            setState('loading')
          }}
        >
          {t('Recharger les échantillons', 'Reload samples')}
        </button>
        {state === 'error' && (
          <button
            className={button}
            onClick={() => {
              setAttempt((n) => n + 1)
              setState('loading')
            }}
          >
            {t('Réessayer la lecture', 'Retry reading')}
          </button>
        )}
        {state !== 'ready' && (
          <button className={button} onClick={() => setState('ready')}>
            {t('Annuler et revenir aux échantillons', 'Cancel and return to samples')}
          </button>
        )}
      </fieldset>
      <div aria-live="polite" aria-atomic="true">
        {state === 'error' && (
          <p role="alert" className="rounded-xl border border-amber-700 p-4">
            {t(
              'Échec de lecture simulé. Aucune donnée n’a été modifiée. Réessayez ou annulez.',
              'Simulated read failure. No data changed. Retry or cancel.',
            )}
          </p>
        )}
        {state === 'loading' && (
          <p role="status" className="p-4">
            {t('Chargement simulé des échantillons…', 'Simulated sample loading…')}
          </p>
        )}
      </div>
      <div aria-busy={state === 'loading'}>{state === 'ready' && children}</div>
    </>
  )
}
