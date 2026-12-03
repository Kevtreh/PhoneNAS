import { useCallback, useEffect, useState } from 'react'

type Policy = {
  service: string
  version: number
  enabled: boolean
  down_duration_s: number
  observed_state: string
  last_result: string | null
  last_attempt_at: string | null
}
type State = { enabled: boolean; actions_enabled: boolean; catalog: string[]; items: Policy[] }

export default function AutoRepairPanel({ token }: { token: string }) {
  const [state, setState] = useState<State | null>(null)
  const [role, setRole] = useState('reader')
  const [service, setService] = useState('')
  const [duration, setDuration] = useState(30)
  const [enabled, setEnabled] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const api = useCallback(
    async (path: string, init: RequestInit = {}) => {
      const response = await fetch(`/api/v1${path}`, {
        ...init,
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      })
      if (!response.ok)
        throw new Error(`Auto-réparation indisponible ou refusée (${response.status}).`)
      return (await response.json()) as unknown
    },
    [token],
  )
  const load = useCallback(
    async (signal?: AbortSignal) => {
      const [data, me] = await Promise.all([
        api('/auto-repair', { signal }),
        api('/auth/me', { signal }),
      ])
      const next = data as State
      setState(next)
      setRole((me as { role: string }).role)
      setService((current) => (next.catalog.includes(current) ? current : (next.catalog[0] ?? '')))
    },
    [api],
  )
  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal).catch(() => {
      if (!controller.signal.aborted) {
        setState(null)
        setMessage('État auto-réparation indisponible.')
      }
    })
    return () => controller.abort()
  }, [load])
  async function save(name: string, active: boolean, seconds: number) {
    if (
      active &&
      !window.confirm(
        `Autoriser les redémarrages automatiques de ${name} après ${seconds} s d’arrêt continu ? Maximum 3 mutations en 10 minutes, compteur partagé avec les actions manuelles.`,
      )
    )
      return
    setBusy(true)
    setMessage('')
    try {
      await api(`/auto-repair/${encodeURIComponent(name)}`, {
        method: 'PUT',
        body: JSON.stringify({ enabled: active, down_duration_s: seconds }),
      })
      await load()
      setMessage(
        'Politique enregistrée et auditée. Aucun redémarrage déclenché par cette sauvegarde.',
      )
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Résultat inconnu.')
    } finally {
      setBusy(false)
    }
  }
  async function remove(item: Policy) {
    if (
      !window.confirm(
        `Supprimer définitivement la politique désactivée ${item.service} ? Aucun service ne sera modifié.`,
      )
    )
      return
    setBusy(true)
    try {
      await api(`/auto-repair/${encodeURIComponent(item.service)}`, {
        method: 'DELETE',
        body: JSON.stringify({ version: item.version, confirm: true }),
      })
      await load()
      setMessage('Politique supprimée et audit conservé.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Résultat inconnu.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <section
      aria-label="Auto-réparation"
      className="space-y-4 rounded-xl border border-neutral-800 p-5"
    >
      <h2 className="text-xl font-semibold">Auto-réparation des services</h2>
      <p role="status">{message}</p>
      <p>
        Automatisation serveur :{' '}
        {state ? (state.enabled ? 'activée' : 'désactivée') : 'indisponible'}. Actions services :{' '}
        {state ? (state.actions_enabled ? 'autorisées' : 'désactivées') : 'indisponibles'}.
      </p>
      <p>
        Services supervisés et autorisés uniquement. Données inconnues/périmées : aucun redémarrage.
        Un arrêt manuel peut être suivi d’une réparation : désactiver la politique ou définir le
        service arrêté dans le profil actif. Désactiver la politique arrête les tentatives futures ;
        un redémarrage déjà engagé ne peut pas être annulé.
      </p>
      <button
        disabled={busy}
        onClick={() => {
          setBusy(true)
          void load()
            .then(() => setMessage('État actualisé.'))
            .catch(() => setMessage('État auto-réparation indisponible.'))
            .finally(() => setBusy(false))
        }}
      >
        Actualiser l’auto-réparation
      </button>
      <ul>
        {state?.items.map((item) => (
          <li key={item.service}>
            {item.service} — {item.enabled ? 'active' : 'désactivée'} — arrêt minimum{' '}
            {item.down_duration_s} s — état {item.observed_state} — résultat{' '}
            {item.last_result ?? 'aucune tentative'} — {item.last_attempt_at ?? 'jamais'}
            {role === 'admin' && (
              <>
                {!item.enabled && (
                  <button disabled={busy} onClick={() => void remove(item)}>
                    Supprimer réparation {item.service}
                  </button>
                )}
                <button
                  disabled={busy || !state.catalog.includes(item.service)}
                  onClick={() => {
                    setService(item.service)
                    setDuration(item.down_duration_s)
                    setEnabled(item.enabled)
                  }}
                >
                  Éditer réparation {item.service}
                </button>
                {item.enabled && (
                  <button
                    disabled={busy}
                    onClick={() => void save(item.service, false, item.down_duration_s)}
                  >
                    Désactiver réparation {item.service}
                  </button>
                )}
              </>
            )}
          </li>
        ))}
      </ul>
      {role === 'admin' && (
        <form
          onSubmit={(event) => {
            event.preventDefault()
            void save(service, enabled, duration)
          }}
        >
          <fieldset disabled={busy || !state?.catalog.length} className="space-x-3">
            <legend>Définir une politique (désactivée par défaut)</legend>
            <label>
              Service à réparer{' '}
              <select
                required
                value={service}
                onChange={(event) => {
                  setService(event.target.value)
                  setEnabled(false)
                  setDuration(30)
                }}
              >
                {state?.catalog.map((name) => (
                  <option key={name}>{name}</option>
                ))}
              </select>
            </label>
            <label>
              Durée d’arrêt continu (s){' '}
              <input
                required
                type="number"
                min={10}
                max={3600}
                value={duration}
                onChange={(event) => setDuration(Number(event.target.value))}
              />
            </label>
            <label>
              <input
                type="checkbox"
                checked={enabled}
                onChange={(event) => setEnabled(event.target.checked)}
              />
              Autoriser l’auto-réparation de ce service
            </label>
            <button>Enregistrer la politique de réparation</button>
          </fieldset>
          {!state?.catalog.length && <p>Aucun service à la fois supervisé et autorisé.</p>}
        </form>
      )}
    </section>
  )
}
