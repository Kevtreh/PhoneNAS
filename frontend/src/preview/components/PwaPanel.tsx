import { useEffect, useState } from 'react'
type InstallPrompt = Event & {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}
export default function PwaPanel({ english }: { english: boolean }) {
  const t = (fr: string, en: string) => (english ? en : fr)
  const [install, setInstall] = useState<InstallPrompt | null>(null)
  const [waiting, setWaiting] = useState<ServiceWorker | null>(null)
  const [state, setState] = useState<'checking' | 'ready' | 'failed' | 'unsupported' | 'installed'>(
    'checking',
  )
  const [help, setHelp] = useState(false)
  useEffect(() => {
    let disposed = false
    let registration: ServiceWorkerRegistration | undefined
    const cleanups: (() => void)[] = []
    const prompt = (event: Event) => {
      event.preventDefault()
      setInstall(event as InstallPrompt)
    }
    const installed = () => {
      setInstall(null)
      setState('installed')
    }
    window.addEventListener('beforeinstallprompt', prompt)
    window.addEventListener('appinstalled', installed)
    if (!import.meta.env.PROD || !('serviceWorker' in navigator)) setState('unsupported')
    else {
      const timeout = window.setTimeout(() => {
        if (!disposed) setState((current) => (current === 'checking' ? 'failed' : current))
      }, 30000)
      cleanups.push(() => window.clearTimeout(timeout))
      const inspect = () => {
        if (!disposed) setWaiting(registration?.waiting ?? null)
      }
      navigator.serviceWorker
        .register('/demo-sw.js', { scope: '/', updateViaCache: 'none' })
        .then((value) => {
          registration = value
          if (disposed) return
          inspect()
          const updated = () => {
            const worker = registration?.installing
            const changed = () => {
              if (worker?.state === 'installed') inspect()
              if (worker?.state === 'redundant' && !disposed) setState('failed')
            }
            worker?.addEventListener('statechange', changed)
            cleanups.push(() => worker?.removeEventListener('statechange', changed))
          }
          updated()
          value.addEventListener('updatefound', updated)
          cleanups.push(() => value.removeEventListener('updatefound', updated))
          return navigator.serviceWorker.ready.then(() => {
            if (!disposed) setState('ready')
          })
        })
        .catch(() => {
          if (!disposed) setState('failed')
        })
    }
    return () => {
      disposed = true
      window.removeEventListener('beforeinstallprompt', prompt)
      window.removeEventListener('appinstalled', installed)
      cleanups.forEach((clean) => clean())
    }
  }, [])
  const activate = () => {
    if (!waiting) return
    navigator.serviceWorker.addEventListener('controllerchange', () => window.location.reload(), {
      once: true,
    })
    waiting.postMessage('ACTIVATE_DEMO_UPDATE')
  }
  return (
    <section
      aria-label={t('Installation et hors ligne', 'Installation and offline')}
      className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/50 p-4 text-xs text-slate-400"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p>
          {state === 'ready'
            ? t(
                'Démo disponible hors ligne après ce chargement réussi.',
                'Demo available offline after this successful load.',
              )
            : state === 'installed'
              ? t('Installation confirmée par le navigateur.', 'Installation confirmed by browser.')
              : state === 'failed'
                ? t(
                    'Cache hors ligne indisponible. Réessayez en rechargeant en ligne.',
                    'Offline cache unavailable. Reload online to retry.',
                  )
                : state === 'unsupported'
                  ? t(
                      'Installation/hors ligne : nécessite un navigateur compatible et HTTPS.',
                      'Install/offline requires a compatible browser and HTTPS.',
                    )
                  : t('Préparation du cache statique…', 'Preparing static cache…')}
        </p>
        <button
          className="min-h-11 rounded-lg border border-slate-700 px-3"
          onClick={async () => {
            if (!install) {
              setHelp(!help)
              return
            }
            try {
              await install.prompt()
              const choice = await install.userChoice
              if (choice.outcome === 'accepted') setHelp(true)
            } catch {
              setHelp(true)
            } finally {
              setInstall(null)
            }
          }}
        >
          {install
            ? t('Installer la démo', 'Install demo')
            : t('Aide installation', 'Installation help')}
        </button>
      </div>
      {help && (
        <p>
          {t(
            'Chrome/Edge : menu Installer si proposé. Safari iOS : Partager → Sur l’écran d’accueil. Cache limité à la démo statique ; données simulées réinitialisées au rechargement. Aucun fichier personnel mis en cache.',
            'Chrome/Edge: use Install when offered. iOS Safari: Share → Add to Home Screen. Cache covers the static demo only; mock state resets on reload. No personal files cached.',
          )}
        </p>
      )}
      {waiting && (
        <div className="space-y-2 text-amber-200">
          <p>
            {t(
              'Mise à jour prête. L’appliquer recharge la page et réinitialise les simulations.',
              'Update ready. Applying reloads the page and resets simulations.',
            )}
          </p>
          <button className="min-h-11 rounded-lg border border-amber-700 px-3" onClick={activate}>
            {t('Appliquer la mise à jour', 'Apply update')}
          </button>
        </div>
      )}
    </section>
  )
}
