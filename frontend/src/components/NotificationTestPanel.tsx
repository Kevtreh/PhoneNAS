import { useCallback, useEffect, useState } from 'react'

type Delivery = {
  id: number
  channel: string
  status: string
  requested_at: string
  result_code: string | null
}
type State = { enabled: boolean; channels: Record<string, boolean>; items: Delivery[] }
const names = ['telegram', 'ntfy', 'email', 'sms'] as const

export default function NotificationTestPanel({ token }: { token: string }) {
  const [role, setRole] = useState<string | null>(null)
  const [state, setState] = useState<State | null>(null)
  const [channel, setChannel] = useState('telegram')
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
          `Test refusé ou indisponible (${response.status}). Ne pas supposer un envoi effectué.`,
        )
      return (await response.json()) as unknown
    },
    [token],
  )
  const load = useCallback(
    async (signal?: AbortSignal) => {
      const me = (await api('/auth/me', { signal })) as { role: string }
      setRole(me.role)
      if (me.role !== 'admin') {
        setState(null)
        return
      }
      const next = (await api('/notification-tests', { signal })) as State
      if (typeof next.enabled !== 'boolean' || !next.channels || !Array.isArray(next.items))
        throw new Error('État des tests indisponible.')
      setState(next)
      setChannel((current) =>
        next.channels[current]
          ? current
          : (names.find((name) => next.channels[name]) ?? 'telegram'),
      )
    },
    [api],
  )
  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal).catch(() => {
      if (!controller.signal.aborted) {
        setState(null)
        setMessage('Tests de notification indisponibles.')
      }
    })
    return () => controller.abort()
  }, [load])
  async function send() {
    if (
      !window.confirm(
        `Envoyer un vrai message de test via ${channel} à la destination configurée côté serveur ? Les SMS peuvent être facturés. Ce test ignore les horaires de silence.`,
      )
    )
      return
    setBusy(true)
    setMessage('')
    try {
      const result = (await api('/notification-tests', {
        method: 'POST',
        body: JSON.stringify({ channel, confirm: true }),
      })) as Delivery
      setMessage(
        `Test #${result.id} mis en file (${result.status}). Ce n’est pas une preuve de livraison : actualiser le résultat.`,
      )
      await load()
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : 'Issue inconnue : actualiser avant tout nouvel essai.',
      )
    } finally {
      setBusy(false)
    }
  }
  if (role !== null && role !== 'admin') return null
  return (
    <section
      aria-label="Test de notification"
      className="space-y-3 rounded-xl border border-neutral-800 p-5"
    >
      <h2 className="text-xl font-semibold">Test de notification</h2>
      <p role="status">{message}</p>
      <p>
        Tests serveur : {state ? (state.enabled ? 'autorisés' : 'désactivés') : 'indisponibles'}.
        Deux flags sont nécessaires côté serveur. Aucun destinataire ou contenu libre n’est envoyé
        par ce formulaire.
      </p>
      <p>
        Un test par compte et par minute, trois globalement. File durable distincte des incidents,
        expiration après deux minutes. « sent » signifie acceptation par le transport, pas lecture
        par le destinataire. Ne pas répéter une issue inconnue sans vérifier le canal.
      </p>
      <button
        disabled={busy}
        onClick={() => {
          setBusy(true)
          void load()
            .then(() => setMessage('Résultats actualisés.'))
            .catch(() => {
              setState(null)
              setMessage('Tests de notification indisponibles.')
            })
            .finally(() => setBusy(false))
        }}
      >
        Actualiser les tests de notification
      </button>
      {role === 'admin' && (
        <>
          <label>
            Canal de test{' '}
            <select
              value={channel}
              disabled={busy || !state}
              onChange={(event) => setChannel(event.target.value)}
            >
              {names.map((name) => (
                <option key={name} value={name} disabled={!state?.channels[name]}>
                  {name}
                  {state?.channels[name] ? '' : ' — non configuré'}
                </option>
              ))}
            </select>
          </label>
          <button
            disabled={busy || !state?.enabled || !state.channels[channel]}
            onClick={() => void send()}
          >
            Envoyer le test confirmé
          </button>
          <ul>
            {state?.items.map((item) => (
              <li key={item.id}>
                #{item.id} — {item.channel} — {item.status} — {item.result_code ?? 'en attente'} —{' '}
                {item.requested_at}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  )
}
