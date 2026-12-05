import { useState } from 'react'

type Entry = {
  id: number
  ts: string
  user_id: number | null
  ip: string | null
  action: string
  target: string | null
  status: string
}
export default function AuditPanel({ token }: { token: string }) {
  const [entries, setEntries] = useState<Entry[]>([])
  const [action, setAction] = useState('')
  const [error, setError] = useState('')
  async function load(before?: number) {
    const query = new URLSearchParams()
    if (action) query.set('action', action)
    if (before) query.set('before', String(before))
    try {
      const response = await fetch(`/api/v1/audit?${query}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error()
      setEntries((await response.json()) as Entry[])
      setError('')
    } catch {
      setError('Journal non accessible')
    }
  }
  return (
    <section className="space-y-3 border-t border-neutral-800 pt-5">
      <h3 className="font-semibold">Journal d’audit</h3>
      <form
        className="flex flex-wrap gap-3"
        onSubmit={(event) => {
          event.preventDefault()
          void load()
        }}
      >
        <label>
          Action à filtrer
          <input
            className="ml-2 rounded bg-neutral-800 p-2"
            value={action}
            onChange={(event) => setAction(event.target.value)}
            maxLength={64}
            pattern="[a-zA-Z0-9_.-]*"
            placeholder="Toutes les actions"
          />
        </label>
        <button>Charger le journal</button>
      </form>
      {error && <p role="alert">{error}</p>}
      <ul className="max-h-64 overflow-auto text-sm">
        {entries.map((entry) => (
          <li key={entry.id} className="border-b border-neutral-800 py-2">
            {new Date(entry.ts).toLocaleString()} · compte {entry.user_id ?? 'système/inconnu'} ·{' '}
            {entry.ip ?? 'IP non applicable'} · {entry.action} · {entry.target ?? '—'} ·{' '}
            {entry.status}
          </li>
        ))}
      </ul>
      {entries.length === 100 && (
        <button
          onClick={() => {
            void load(entries.at(-1)?.id)
          }}
        >
          Événements plus anciens
        </button>
      )}
    </section>
  )
}
