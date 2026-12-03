import { useEffect, useState } from 'react'

type Service = {
  manageable?: boolean
  name: string
  state: string | null
  pid: number | null
  uptime_s: number | null
}
type Event = { id: number; ts: string; name: string; state: string; previous_state: string | null }

export default function ServicesPanel({ token }: { token: string }) {
  const [items, setItems] = useState<Service[]>([])
  const [events, setEvents] = useState<Event[]>([])
  const [stale, setStale] = useState(true)
  const [error, setError] = useState('')
  const [canOperate, setCanOperate] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [generation, setGeneration] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    async function update() {
      try {
        const headers = { Authorization: `Bearer ${token}` }
        const [states, transitions, identity] = await Promise.all([
          fetch('/api/v1/services', { headers, signal: controller.signal }),
          fetch('/api/v1/services/events', { headers, signal: controller.signal }),
          fetch('/api/v1/auth/me', { headers, signal: controller.signal }),
        ])
        if (!states.ok || !transitions.ok || !identity.ok) throw new Error()
        const data = (await states.json()) as { items: Service[]; stale: boolean }
        const user = (await identity.json()) as { role: string }
        setCanOperate(user.role === 'admin' || user.role === 'operator')
        setItems(data.items)
        setStale(data.stale)
        setEvents((await transitions.json()) as Event[])
        setError('')
      } catch {
        if (!controller.signal.aborted) {
          setError('Supervision des services indisponible')
          setStale(true)
        }
      }
      if (!controller.signal.aborted)
        timer = setTimeout(() => {
          void update()
        }, 15000)
    }
    void update()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [token, generation])
  async function act(name: string, action: string) {
    if (!window.confirm(`Confirmer ${action} sur ${name} ? Cette action modifie un service.`))
      return
    setBusy(true)
    setMessage('')
    try {
      const response = await fetch(`/api/v1/services/${encodeURIComponent(name)}/actions`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ action }),
      })
      if (!response.ok)
        throw new Error(
          response.status === 429
            ? 'Budget de tentatives épuisé pour 10 minutes.'
            : 'Action non confirmée : vérifier l’état du service et le journal.',
        )
      setMessage('Action confirmée et auditée. Actualisation de la supervision…')
      setGeneration((value) => value + 1)
    } catch (failure) {
      setMessage(
        failure instanceof Error
          ? failure.message
          : 'Résultat inconnu : vérifier le service avant de réessayer.',
      )
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="space-y-4 rounded-xl border border-neutral-800 p-5">
      <h2 className="text-xl font-semibold">Services supervisés</h2>
      {error && <p role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
      {stale && (
        <p role="status" className="text-amber-300">
          État ancien ou collecte en attente — ne pas considérer ces données comme actuelles.
        </p>
      )}
      {!items.length && <p className="text-neutral-400">Aucun service autorisé configuré.</p>}
      {items.some((item) => item.state === 'down') && (
        <p role="alert" className="text-red-300">
          Un service supervisé est arrêté.
        </p>
      )}
      <ul>
        {items.map((item) => (
          <li key={item.name} className="flex flex-wrap gap-4 border-b border-neutral-800 py-3">
            <strong>{item.name}</strong>
            <span>
              {item.state === 'up'
                ? 'En marche'
                : item.state === 'down'
                  ? 'Arrêté'
                  : 'Indisponible'}
            </span>
            <span>PID : {item.pid ?? '—'}</span>
            <span>Durée de cet état : {item.uptime_s ?? '—'} s</span>
            {canOperate && item.manageable && (
              <div className="flex gap-3">
                {(['start', 'stop', 'restart'] as const).map((action) => (
                  <button
                    key={action}
                    disabled={busy || stale || item.state === null}
                    className="rounded border border-neutral-600 px-3 py-1 disabled:opacity-40"
                    onClick={() => {
                      void act(item.name, action)
                    }}
                  >
                    {action === 'start' ? 'Démarrer' : action === 'stop' ? 'Arrêter' : 'Redémarrer'}{' '}
                    {item.name}
                  </button>
                ))}
              </div>
            )}
          </li>
        ))}
      </ul>
      <h3 className="font-semibold">Derniers changements</h3>
      {!events.length && <p className="text-neutral-400">Aucun événement enregistré.</p>}
      <ul className="max-h-64 overflow-auto text-sm">
        {events.map((event) => (
          <li key={event.id} className="py-1">
            {new Date(event.ts).toLocaleString()} · {event.name} ·{' '}
            {event.previous_state ?? 'inconnu'} → {event.state}
          </li>
        ))}
      </ul>
    </section>
  )
}
