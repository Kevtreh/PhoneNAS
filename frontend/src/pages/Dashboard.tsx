import SessionsPanel from '../components/SessionsPanel'
import NasBackupsPanel from '../components/NasBackupsPanel'
import NasSharesPanel from '../components/NasSharesPanel'
import NasPanel from '../components/NasPanel'
import DiagnosticsPanel from '../components/DiagnosticsPanel'
import ServicePortsPanel from '../components/ServicePortsPanel'
import AutomationsPanel from '../components/AutomationsPanel'
import NotificationTestPanel from '../components/NotificationTestPanel'
import MaintenanceModePanel from '../components/MaintenanceModePanel'
import AutoRepairPanel from '../components/AutoRepairPanel'
import AlertsPanel from '../components/AlertsPanel'
import { useEffect, useState } from 'react'
import MaintenancePanel from '../components/MaintenancePanel'
import LogsPanel from '../components/LogsPanel'
import HistoryChart from '../components/HistoryChart'
import ServicesPanel from '../components/ServicesPanel'
import UsersPanel from '../components/UsersPanel'
import { parseEvents } from '../lib/sse'

type Snapshot = {
  timestamp: string
  metrics: Record<string, Record<string, number | string | null> | null>
}
const base = '/api/v1'

export default function Dashboard() {
  const [token, setToken] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [otp, setOtp] = useState('')
  const [error, setError] = useState('')
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null)
  const [history, setHistory] = useState<Snapshot[]>([])
  const [hours, setHours] = useState('24')

  useEffect(() => {
    if (!token) return
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    async function update() {
      try {
        const response = await fetch(`${base}/system/stream`, {
          headers: { Authorization: `Bearer ${token}` },
          signal: controller.signal,
        })
        if (response.status === 401) {
          const renewed = await fetch(`${base}/auth/refresh`, {
            method: 'POST',
            signal: controller.signal,
          })
          if (renewed.ok) {
            const data = (await renewed.json()) as { access_token: string }
            setToken(data.access_token)
          } else {
            setToken('')
            setError('Session expirée. Reconnectez-vous.')
          }
          return
        }
        if (!response.ok || !response.body) throw new Error('Collecte indisponible')
        const reader = response.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ''
        try {
          while (!controller.signal.aborted) {
            const chunk = await reader.read()
            if (chunk.done) break
            buffer += decoder.decode(chunk.value, { stream: true })
            if (buffer.length > 1048576) throw new Error('Flux invalide')
            const parsed = parseEvents(buffer)
            buffer = parsed.rest
            for (const event of parsed.events) {
              const sample = event as Snapshot
              if (!sample || typeof sample.timestamp !== 'string' || !sample.metrics)
                throw new Error('Mesure invalide')
              setSnapshot(sample)
              setError('')
            }
          }
        } finally {
          reader.releaseLock()
        }
      } catch {
        if (!controller.signal.aborted) setError('Impossible de joindre le collecteur.')
      }
      if (!controller.signal.aborted)
        timer = setTimeout(() => {
          void update()
        }, 5000)
    }
    void update()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [token])

  useEffect(() => {
    if (!token) return
    const controller = new AbortController()
    setHistory([])
    void fetch(`${base}/system/metrics?hours=${hours}`, {
      headers: { Authorization: `Bearer ${token}` },
      signal: controller.signal,
    })
      .then(async (r) => {
        if (r.ok) setHistory((await r.json()) as Snapshot[])
        else setError('Historique indisponible')
      })
      .catch(() => {
        if (!controller.signal.aborted) setError('Historique indisponible')
      })
    return () => controller.abort()
  }, [token, hours])

  async function login(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    try {
      const response = await fetch(`${base}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password, otp }),
      })
      setPassword('')
      setOtp('')
      if (!response.ok) {
        setError(
          response.status === 429
            ? 'Trop de tentatives. Réessayez dans 15 minutes.'
            : 'Connexion refusée',
        )
        return
      }
      const data = (await response.json()) as { access_token: string }
      setToken(data.access_token)
    } catch {
      setPassword('')
      setOtp('')
      setError('Serveur inaccessible')
    }
  }

  async function logout() {
    try {
      const response = await fetch(`${base}/auth/logout`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) {
        setError('Déconnexion serveur non confirmée')
        return
      }
      setToken('')
      setSnapshot(null)
      setHistory([])
    } catch {
      setError('Déconnexion serveur non confirmée')
    }
  }

  async function download() {
    try {
      const response = await fetch(`${base}/system/export.csv?hours=${hours}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error()
      const url = URL.createObjectURL(await response.blob())
      const link = document.createElement('a')
      link.href = url
      link.download = 'metrics.csv'
      link.click()
      URL.revokeObjectURL(url)
    } catch {
      setError('Export indisponible')
    }
  }

  return (
    <main className="mx-auto min-h-screen max-w-6xl space-y-8 p-6 text-neutral-100">
      <header className="flex items-center justify-between border-b border-neutral-800 pb-6">
        <div>
          <p className="text-sm uppercase tracking-widest text-teal-400">Console de supervision</p>
          <h1 className="text-3xl font-bold">PhoneNAS</h1>
        </div>
        {token && (
          <button
            onClick={() => {
              void logout()
            }}
          >
            Déconnexion
          </button>
        )}
      </header>
      {error && (
        <p role="alert" className="rounded bg-red-950 p-4 text-red-200">
          {error}
        </p>
      )}
      {!token ? (
        <form
          onSubmit={(e) => {
            void login(e)
          }}
          className="mx-auto max-w-sm space-y-5 rounded-xl border border-neutral-800 bg-neutral-900 p-6"
        >
          <h2 className="text-xl font-semibold">Connexion sécurisée</h2>
          <label className="block">
            Utilisateur
            <input
              className="mt-2 w-full rounded bg-neutral-800 p-3"
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              maxLength={64}
            />
          </label>
          <label className="block">
            Mot de passe
            <input
              className="mt-2 w-full rounded bg-neutral-800 p-3"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              maxLength={256}
            />
          </label>
          <label className="block">
            Code TOTP (si configuré)
            <input
              className="mt-2 w-full rounded bg-neutral-800 p-3"
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              pattern="[0-9]{6}"
              minLength={6}
              maxLength={6}
              value={otp}
              onChange={(event) => setOtp(event.target.value)}
            />
          </label>
          <button className="w-full rounded bg-teal-400 p-3 font-semibold text-neutral-950">
            Se connecter
          </button>
          <p className="text-sm text-neutral-400">
            Compte initial créé localement avec la commande d’initialisation. Aucun compte par
            défaut.
          </p>
        </form>
      ) : (
        <>
          <section>
            <h2 className="text-xl font-semibold">Vue d’ensemble</h2>
            <p className="text-sm text-neutral-400">
              {snapshot
                ? `Dernière mesure : ${new Date(snapshot.timestamp).toLocaleString()}`
                : 'En attente de la première mesure…'}{' '}
              · Supervision sécurisée
            </p>
          </section>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {Object.entries(snapshot?.metrics ?? {}).map(([name, values]) => (
              <article
                key={name}
                className="rounded-xl border border-neutral-800 bg-neutral-900 p-5"
              >
                <h3 className="mb-4 text-lg font-semibold capitalize text-teal-300">{name}</h3>
                <dl className="space-y-3">
                  {Object.entries(values ?? { status: null }).map(([key, value]) => (
                    <div key={key}>
                      <dt className="text-xs text-neutral-400">{key}</dt>
                      <dd className="font-mono">
                        {value === null
                          ? 'Indisponible'
                          : typeof value === 'number'
                            ? key.endsWith('_bytes')
                              ? `${(value / 1073741824).toFixed(2)} Gio`
                              : value.toFixed(1)
                            : value}
                      </dd>
                    </div>
                  ))}
                </dl>
              </article>
            ))}
          </section>
          <HistoryChart
            history={history}
            hours={hours}
            onHours={setHours}
            onDownload={() => {
              void download()
            }}
          />
          <MaintenanceModePanel token={token} />
          <ServicesPanel token={token} />
          <ServicePortsPanel token={token} />
          <DiagnosticsPanel token={token} />
          <NasPanel token={token} />
          <NasSharesPanel token={token} />
          <NasBackupsPanel token={token} />
          <AutoRepairPanel token={token} />
          <LogsPanel token={token} />
          <MaintenancePanel token={token} />
          <AlertsPanel token={token} />
          <AutomationsPanel token={token} />
          <NotificationTestPanel token={token} />
          <SessionsPanel token={token} />
          <UsersPanel token={token} />
        </>
      )}
    </main>
  )
}
