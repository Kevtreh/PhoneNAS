import { useCallback, useEffect, useState } from 'react'

type Rule = {
  name: string
  metric_key: string
  operator: string
  threshold: number
  hysteresis: number
  duration_s: number
  cooldown_s: number
  severity: string
  channels: string[]
  enabled: boolean
  quiet_start: number | null
  quiet_end: number | null
}
type SavedRule = Rule & { id: number; version: number; observed_state: string }
type Episode = {
  id: number
  metric_key: string
  severity: string
  status: string
  opened_at: string
}
const empty: Rule = {
  name: '',
  metric_key: '',
  operator: 'ge',
  threshold: 60,
  hysteresis: 0,
  duration_s: 60,
  cooldown_s: 900,
  severity: 'warning',
  channels: [],
  enabled: false,
  quiet_start: null,
  quiet_end: null,
}

export default function AlertsPanel({ token }: { token: string }) {
  const [rules, setRules] = useState<SavedRule[]>([])
  const [episodes, setEpisodes] = useState<Episode[]>([])
  const [role, setRole] = useState('reader')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [draft, setDraft] = useState<Rule>(empty)
  const [editing, setEditing] = useState<number | null>(null)
  const [status, setStatus] = useState('')
  const [severity, setSeverity] = useState('')
  const [enabled, setEnabled] = useState(false)
  const [before, setBefore] = useState<number | null>(null)
  const api = useCallback(
    async (path: string, init: RequestInit = {}) => {
      const response = await fetch(`/api/v1${path}`, {
        ...init,
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      })
      if (!response.ok)
        throw new Error(`Alertes : opération refusée ou indisponible (${response.status}).`)
      return (await response.json()) as unknown
    },
    [token],
  )
  const load = useCallback(
    async (signal?: AbortSignal) => {
      const query = new URLSearchParams()
      if (status) query.set('status', status)
      if (severity) query.set('severity', severity)
      if (before) query.set('before', String(before))
      const [items, saved, me, channels] = await Promise.all([
        api(`/alerts?${query}`, { signal }),
        api('/alerts/rules', { signal }),
        api('/auth/me', { signal }),
        api('/alerts/channels', { signal }),
      ])
      setEpisodes(items as Episode[])
      setRules(saved as SavedRule[])
      setRole((me as { role: string }).role)
      setEnabled((channels as { enabled: boolean }).enabled)
    },
    [api, before, severity, status],
  )
  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal).catch(() => {
      if (!controller.signal.aborted)
        setMessage('Alertes indisponibles. Réessayer avec Actualiser.')
    })
    return () => controller.abort()
  }, [load])
  async function perform(action: () => Promise<unknown>) {
    setBusy(true)
    setMessage('')
    try {
      await action()
      await load()
      setMessage('Opération confirmée par le serveur.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Opération indisponible.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <section aria-label="Alertes" className="space-y-4 rounded-xl border border-neutral-800 p-5">
      <h2 className="text-xl font-semibold">Règles et historique des alertes</h2>
      <p>
        Notifications externes : {enabled ? 'activées côté serveur' : 'désactivées côté serveur'}.
        Les secrets restent dans l’environnement du serveur. Les alertes critiques ignorent le
        silence UTC. Les SMS peuvent être facturés.
      </p>
      <p role="status">{message}</p>
      <button disabled={busy} onClick={() => void perform(() => load())}>
        Actualiser les alertes
      </button>
      <label>
        État{' '}
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value)
            setBefore(null)
          }}
        >
          <option value="">Tous</option>
          <option value="open">Ouvertes</option>
          <option value="acknowledged">Acquittées</option>
          <option value="resolved">Résolues</option>
        </select>
      </label>
      <label>
        Sévérité du filtre{' '}
        <select
          value={severity}
          onChange={(e) => {
            setSeverity(e.target.value)
            setBefore(null)
          }}
        >
          <option value="">Toutes</option>
          {['info', 'warning', 'critical'].map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      </label>
      <ul>
        {episodes.map((item) => (
          <li key={item.id}>
            #{item.id} — {item.metric_key} — {item.severity} — {item.status} — {item.opened_at}
            {role !== 'reader' && item.status !== 'resolved' && (
              <>
                <button
                  disabled={busy || item.status === 'acknowledged'}
                  onClick={() =>
                    void perform(() => api(`/alerts/${item.id}/ack`, { method: 'POST' }))
                  }
                >
                  Acquitter #{item.id}
                </button>
                <button
                  disabled={busy}
                  onClick={() => {
                    if (
                      window.confirm('Résoudre manuellement cette alerte sans corriger sa cause ?')
                    )
                      void perform(() => api(`/alerts/${item.id}/resolve`, { method: 'POST' }))
                  }}
                >
                  Résoudre #{item.id}
                </button>
              </>
            )}
          </li>
        ))}
      </ul>
      {episodes.length === 0 && <p>Aucune alerte dans cette page.</p>}
      <button
        disabled={busy || episodes.length < 100}
        onClick={() => setBefore(episodes.at(-1)?.id ?? null)}
      >
        Alertes plus anciennes
      </button>
      <button disabled={busy || before === null} onClick={() => setBefore(null)}>
        Première page
      </button>
      <ul>
        {rules.map((rule) => (
          <li key={rule.id}>
            {rule.name} — {rule.enabled ? 'active' : 'désactivée'} — {rule.observed_state}
            {role === 'admin' && (
              <button
                disabled={busy}
                onClick={() => {
                  const { id, version, observed_state, ...body } = rule
                  void version
                  void observed_state
                  setEditing(id)
                  setDraft(body)
                }}
              >
                Modifier {rule.name}
              </button>
            )}
          </li>
        ))}
      </ul>
      {role === 'admin' && (
        <form
          className="space-y-3"
          onSubmit={(e) => {
            e.preventDefault()
            if (
              draft.enabled &&
              !window.confirm(
                'Activer cette règle ? Si le serveur autorise les notifications, des envois externes seront possibles.',
              )
            )
              return
            void perform(async () => {
              await api(`/alerts/rules${editing === null ? '' : `/${editing}`}`, {
                method: editing === null ? 'POST' : 'PUT',
                body: JSON.stringify(draft),
              })
              setDraft(empty)
              setEditing(null)
            })
          }}
        >
          <h3>
            {editing === null
              ? 'Créer une règle désactivée par défaut'
              : `Modifier la règle #${editing}`}
          </h3>
          <p>
            Modifier clôture l’épisode précédent et réinitialise la durée. Hystérésis réservée aux
            inégalités ; bornes de silence UTC distinctes, toutes deux vides ou renseignées.
          </p>
          <fieldset disabled={busy}>
            <label>
              Nom de règle{' '}
              <input
                required
                maxLength={64}
                pattern="[A-Za-z0-9_. \-]+"
                value={draft.name}
                onChange={(e) => setDraft({ ...draft, name: e.target.value })}
              />
            </label>
            <label>
              Métrique provider.key{' '}
              <input
                required
                maxLength={192}
                value={draft.metric_key}
                onChange={(e) => setDraft({ ...draft, metric_key: e.target.value })}
              />
            </label>
            <label>
              Comparateur{' '}
              <select
                value={draft.operator}
                onChange={(e) => setDraft({ ...draft, operator: e.target.value })}
              >
                {['gt', 'ge', 'lt', 'le', 'eq', 'ne'].map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
            {(
              [
                ['threshold', 'Seuil', -1e15, 1e15],
                ['hysteresis', 'Hystérésis', 0, 1e15],
                ['duration_s', 'Durée en secondes', 0, 86400],
                ['cooldown_s', 'Cooldown en secondes', 60, 86400],
              ] as const
            ).map(([key, label, min, max]) => (
              <label key={key}>
                {label}{' '}
                <input
                  required
                  type="number"
                  min={min}
                  max={max}
                  step={key === 'threshold' || key === 'hysteresis' ? 'any' : 1}
                  value={draft[key]}
                  onChange={(e) => setDraft({ ...draft, [key]: Number(e.target.value) })}
                />
              </label>
            ))}
            <label>
              Sévérité de règle{' '}
              <select
                value={draft.severity}
                onChange={(e) => setDraft({ ...draft, severity: e.target.value })}
              >
                {['info', 'warning', 'critical'].map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
            {(['quiet_start', 'quiet_end'] as const).map((key) => (
              <label key={key}>
                {key === 'quiet_start' ? 'Début silence UTC' : 'Fin silence UTC'}{' '}
                <input
                  type="number"
                  min={0}
                  max={23}
                  value={draft[key] ?? ''}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      [key]: e.target.value === '' ? null : Number(e.target.value),
                    })
                  }
                />
              </label>
            ))}
            {['telegram', 'ntfy', 'email', 'sms'].map((channel) => (
              <label key={channel}>
                <input
                  type="checkbox"
                  checked={draft.channels.includes(channel)}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      channels: e.target.checked
                        ? [...draft.channels, channel]
                        : draft.channels.filter((v) => v !== channel),
                    })
                  }
                />
                {channel}
              </label>
            ))}
            <label>
              <input
                type="checkbox"
                checked={draft.enabled}
                onChange={(e) => setDraft({ ...draft, enabled: e.target.checked })}
              />
              Règle active
            </label>
            <button type="submit">Enregistrer la règle</button>
            <button
              type="button"
              onClick={() => {
                setDraft(empty)
                setEditing(null)
              }}
            >
              Annuler la modification
            </button>
          </fieldset>
        </form>
      )}
    </section>
  )
}
