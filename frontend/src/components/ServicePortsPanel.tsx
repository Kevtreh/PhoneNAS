import { useState } from 'react'

type Inventory = {
  status: string
  timestamp: string
  service_sample_stale: boolean
  unresolved_services: string[]
  items: { protocol: string; family: string; port: number; binding: string; services: string[] }[]
}
export default function ServicePortsPanel({ token }: { token: string }) {
  const [data, setData] = useState<Inventory | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function load() {
    setBusy(true)
    setError('')
    setData(null)
    try {
      const response = await fetch('/api/v1/services/ports', {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error()
      setData((await response.json()) as Inventory)
    } catch {
      setError('Inventaire indisponible ou accès refusé (opérateur requis).')
    } finally {
      setBusy(false)
    }
  }
  return (
    <section
      className="space-y-3 rounded-xl border border-neutral-800 p-5"
      aria-label="Ports locaux"
    >
      <h2 className="text-xl font-semibold">Ports locaux et services</h2>
      <p>
        Lecture seule, sans scan réseau. TCP en écoute et UDP non connectés. Cache 10 s ; aucun
        rattachement par simple numéro de port. Seul le PID direct supervisé est recherché, pas ses
        enfants.
      </p>
      <button disabled={busy} onClick={() => void load()}>
        Lire les ports locaux
      </button>
      {error && <p role="status">{error}</p>}
      {data && (
        <>
          <p role="status">
            État : {data.status} — {data.timestamp}
          </p>
          {data.service_sample_stale && (
            <p>Échantillon services périmé ou absent : rattachement désactivé.</p>
          )}
          {!!data.unresolved_services.length && (
            <p>Descripteurs non vérifiables : {data.unresolved_services.join(', ')}</p>
          )}
          <p>
            Une liste vide ou partielle ne prouve pas l’absence de socket ; Android peut en
            interdire la lecture. « Non attribué » ne signifie pas service arrêté. Aucune preuve
            d’accessibilité distante.
          </p>
          <ul>
            {data.items.map((item, index) => (
              <li key={index}>
                {item.protocol}/{item.family} :{item.port} —{' '}
                {item.binding === 'wildcard'
                  ? 'toutes adresses locales'
                  : 'adresse spécifique masquée'}{' '}
                — {item.services.join(', ') || 'Non attribué'}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  )
}
