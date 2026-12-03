import { useEffect, useState } from 'react'
import { parseEvents } from '../lib/sse'

type Entry = { ts: string; action: string; status: string; level: string; message?: string }
export default function LogsPanel({ token }: { token: string }) {
  const [sources, setSources] = useState<string[]>([])
  const [source, setSource] = useState('')
  const [query, setQuery] = useState('')
  const [entries, setEntries] = useState<Entry[]>([])
  const [error, setError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    void fetch('/api/v1/service-logs', {
      headers: { Authorization: `Bearer ${token}` },
      signal: controller.signal,
    })
      .then(async (response) => {
        if (!response.ok) throw new Error()
        const data = (await response.json()) as { items: string[] }
        setSources(data.items)
        setSource(data.items[0] ?? '')
      })
      .catch(() => {
        if (!controller.signal.aborted) setError('Sources de logs indisponibles')
      })
    return () => controller.abort()
  }, [token])
  useEffect(() => {
    if (!source) return
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    setEntries([])
    async function connect() {
      try {
        const response = await fetch(
          `/api/v1/service-logs/${encodeURIComponent(source)}/stream?q=${encodeURIComponent(query)}`,
          { headers: { Authorization: `Bearer ${token}` }, signal: controller.signal },
        )
        if (!response.ok || !response.body) throw new Error()
        const reader = response.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ''
        try {
          while (!controller.signal.aborted) {
            const chunk = await reader.read()
            if (chunk.done) break
            buffer += decoder.decode(chunk.value, { stream: true })
            if (buffer.length > 262144) throw new Error()
            const parsed = parseEvents(buffer)
            buffer = parsed.rest
            for (const event of parsed.events) {
              const snapshot = event as { items: Entry[]; status: string }
              if (!Array.isArray(snapshot.items)) throw new Error()
              setEntries(snapshot.items)
              setError(snapshot.status === 'ok' ? '' : 'Source indisponible')
            }
          }
        } finally {
          reader.releaseLock()
        }
      } catch {
        if (!controller.signal.aborted) setError('Flux de logs indisponible')
      }
      if (!controller.signal.aborted)
        timer = setTimeout(() => {
          void connect()
        }, 2000)
    }
    void connect()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [token, source, query])
  return (
    <section className="space-y-3 rounded-xl border border-neutral-800 p-5">
      <h2 className="text-xl font-semibold">Logs normalisés en direct</h2>
      <p className="text-sm text-neutral-400">
        Formats serveur : JSON sûr, HTTP common/combined, SSH ISO et statuts runit. Identités,
        adresses, URI, en-têtes et messages libres supprimés ; les lignes inconnues ne sont pas
        affichées. Aucun horodatage inventé.
      </p>
      {error && <p role="status">{error}</p>}
      {!sources.length ? (
        <p>Aucune source autorisée configurée.</p>
      ) : (
        <div className="flex flex-wrap gap-4">
          <label>
            Source de logs
            <select
              className="ml-2 rounded bg-neutral-800 p-2"
              value={source}
              onChange={(e) => setSource(e.target.value)}
            >
              {sources.map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
          </label>
          <label>
            Filtrer les événements
            <input
              className="ml-2 rounded bg-neutral-800 p-2"
              value={query}
              maxLength={64}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
        </div>
      )}
      <ul className="max-h-64 overflow-auto font-mono text-sm">
        {entries.map((entry, index) => (
          <li key={index}>
            {entry.ts} · {entry.level} · {entry.action} · {entry.status}
            {entry.message ? ` · ${entry.message}` : ''}
          </li>
        ))}
      </ul>
    </section>
  )
}
