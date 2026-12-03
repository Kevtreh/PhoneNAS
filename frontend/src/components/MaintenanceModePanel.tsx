import { useCallback, useEffect, useState } from 'react'

type Mode = {
  enabled: boolean
  version: number
  backup_status: string
  backup_configured: boolean
  backup_at: string | null
  backup_bytes: number | null
}

function readMode(value: unknown): Mode {
  if (!value || typeof value !== 'object') throw new Error('État maintenance invalide.')
  const candidate = value as Mode
  if (
    typeof candidate.enabled !== 'boolean' ||
    !Number.isInteger(candidate.version) ||
    candidate.version < 0 ||
    typeof candidate.backup_status !== 'string' ||
    typeof candidate.backup_configured !== 'boolean' ||
    (candidate.backup_at !== null && typeof candidate.backup_at !== 'string') ||
    (candidate.backup_bytes !== null &&
      (!Number.isInteger(candidate.backup_bytes) || candidate.backup_bytes < 0))
  )
    throw new Error('État maintenance invalide.')
  return candidate
}

export default function MaintenanceModePanel({ token }: { token: string }) {
  const [mode, setMode] = useState<Mode | null>(null)
  const [role, setRole] = useState('reader')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const api = useCallback(
    async (path: string, init: RequestInit = {}) => {
      const response = await fetch(`/api/v1${path}`, {
        ...init,
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      })
      if (!response.ok)
        throw new Error(
          `Maintenance refusée ou indisponible (${response.status}). Actualiser avant de réessayer.`,
        )
      return (await response.json()) as unknown
    },
    [token],
  )
  const load = useCallback(
    async (signal?: AbortSignal) => {
      const [state, me] = await Promise.all([
        api('/maintenance/mode', { signal }),
        api('/auth/me', { signal }),
      ])
      const next = readMode(state)
      setMode((current) => (!current || next.version >= current.version ? next : current))
      setRole((me as { role: string }).role)
    },
    [api],
  )
  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal).catch(() => {
      if (!controller.signal.aborted) {
        setMode(null)
        setMessage('État maintenance indisponible ; ne pas supposer les opérations autorisées.')
      }
    })
    // Rafraîchissement léger pour propager la bannière aux autres sessions.
    const timer = setInterval(() => {
      void load(controller.signal).catch(() => {
        if (!controller.signal.aborted) {
          setMode(null)
          setMessage('État maintenance indisponible ; actualiser.')
        }
      })
    }, 30000)
    return () => {
      controller.abort()
      clearInterval(timer)
    }
  }, [load])
  async function perform(backup: boolean) {
    if (!mode) return
    const prompt = backup
      ? 'Créer une copie SQLite privée non chiffrée ? Elle contient des données sensibles. Pas de purge automatique ni de redémarrage.'
      : mode.enabled
        ? 'Quitter la maintenance et autoriser à nouveau les nouvelles opérations lourdes et les réparations ?'
        : 'Activer la maintenance ? Les opérations déjà engagées peuvent continuer ; aucun redémarrage ne sera déclenché.'
    if (!window.confirm(prompt)) return
    setBusy(true)
    setMessage('')
    try {
      const next = readMode(
        await api(`/maintenance/mode${backup ? '/backup' : ''}`, {
          method: backup ? 'POST' : 'PUT',
          body: JSON.stringify({
            version: mode.version,
            confirm: true,
            ...(!backup ? { enabled: !mode.enabled } : {}),
          }),
        }),
      )
      setMode(next)
      setMessage(
        backup
          ? next.backup_status === 'ready'
            ? 'Copie SQLite vérifiée créée. Aucun redémarrage exécuté.'
            : `Sauvegarde ${next.backup_status} : ne pas redémarrer. Le mode maintenance reste actif.`
          : 'Mode confirmé par le serveur.',
      )
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Issue inconnue ; actualiser.')
      setMode(null)
    } finally {
      setBusy(false)
    }
  }
  return (
    <section
      aria-label="Mode maintenance"
      className="space-y-3 rounded-xl border border-amber-700 p-5"
    >
      <h2 className="text-xl font-semibold">Mode maintenance</h2>
      {mode?.enabled && (
        <p role="alert" className="font-semibold text-amber-300">
          Maintenance active : nouvelles opérations lourdes et auto-réparation suspendues.
        </p>
      )}
      <p>État : {mode ? (mode.enabled ? 'actif' : 'inactif') : 'indisponible'}.</p>
      <p role="status">{message}</p>
      <p>
        Les opérations déjà engagées, la collecte et les connexions ne sont pas interrompues. La
        copie porte sur SQLite seulement : ni fichiers NAS ni secrets de configuration. Ce n’est pas
        une sauvegarde chiffrée Phase 4.
      </p>
      {mode && (
        <p>
          Copie SQLite : {mode.backup_status} — {mode.backup_at ?? 'jamais'} —{' '}
          {mode.backup_bytes ?? 0} octets. Une copie prête de moins de 15 minutes est exigée pour un
          redémarrage de service pendant la maintenance.
        </p>
      )}
      <button
        disabled={busy}
        onClick={() => {
          setBusy(true)
          void load()
            .then(() => setMessage('État actualisé.'))
            .catch(() => {
              setMode(null)
              setMessage('État maintenance indisponible.')
            })
            .finally(() => setBusy(false))
        }}
      >
        Actualiser le mode maintenance
      </button>
      {role === 'admin' && (
        <>
          <button disabled={busy || !mode} onClick={() => void perform(false)}>
            {mode?.enabled ? 'Quitter la maintenance' : 'Activer la maintenance'}
          </button>
          <button
            disabled={busy || !mode?.enabled || !mode.backup_configured}
            onClick={() => void perform(true)}
          >
            Créer la copie SQLite préalable
          </button>
          {mode && !mode.backup_configured && (
            <p>Sauvegarde non configurée : définir un répertoire privé côté serveur.</p>
          )}
        </>
      )}
    </section>
  )
}
