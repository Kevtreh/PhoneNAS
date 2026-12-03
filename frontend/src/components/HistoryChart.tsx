import { useMemo, useState } from 'react'

type Sample = {
  timestamp: string
  metrics: Record<string, Record<string, number | string | null> | null>
}

export default function HistoryChart({
  history,
  hours,
  onHours,
  onDownload,
}: {
  history: Sample[]
  hours: string
  onHours: (value: string) => void
  onDownload: () => void
}) {
  const [metric, setMetric] = useState('cpu.usage_percent')
  const [start, setStart] = useState(0)
  const [end, setEnd] = useState(100)
  const keys = useMemo(() => {
    const result = new Set(['cpu.usage_percent'])
    for (const sample of history)
      for (const [provider, values] of Object.entries(sample.metrics))
        for (const [key, value] of Object.entries(values ?? {}))
          if (typeof value === 'number') result.add(`${provider}.${key}`)
    return [...result].sort()
  }, [history])
  const series = useMemo(
    () =>
      history
        .map((sample) => {
          const dot = metric.indexOf('.')
          const value = sample.metrics[metric.slice(0, dot)]?.[metric.slice(dot + 1)]
          return {
            ts: Date.parse(sample.timestamp),
            value: typeof value === 'number' && Number.isFinite(value) ? value : null,
          }
        })
        .filter((point) => Number.isFinite(point.ts)),
    [history, metric],
  )
  const first = series[0]?.ts ?? 0
  const span = Math.max(1, (series.at(-1)?.ts ?? first) - first)
  const left = first + (span * start) / 100
  const right = first + (span * end) / 100
  const visible = series.filter((point) => point.ts >= left && point.ts <= right)
  const values = visible.flatMap((point) => (point.value === null ? [] : [point.value]))
  const low = Math.min(0, ...values)
  const high = Math.max(low + 1, ...values)
  return (
    <section className="space-y-4 rounded-xl border border-neutral-800 p-5">
      <h2 className="text-xl font-semibold">Historique des métriques</h2>
      <div className="flex flex-wrap items-center gap-4">
        <label>
          Période{' '}
          <select
            className="rounded bg-neutral-800 p-2"
            value={hours}
            onChange={(event) => {
              setStart(0)
              setEnd(100)
              onHours(event.target.value)
            }}
          >
            <option value="1">1 heure</option>
            <option value="24">24 heures</option>
            <option value="168">7 jours</option>
            <option value="720">30 jours</option>
          </select>
        </label>
        <label>
          Métrique{' '}
          <select
            className="max-w-72 rounded bg-neutral-800 p-2"
            value={metric}
            onChange={(event) => setMetric(event.target.value)}
          >
            {keys.map((key) => (
              <option key={key}>{key}</option>
            ))}
          </select>
        </label>
        <button className="rounded border border-teal-500 px-4 py-2" onClick={onDownload}>
          Exporter CSV
        </button>
      </div>
      <div className="flex flex-wrap gap-6">
        <label>
          Début du zoom : {start} %{' '}
          <input
            type="range"
            min={0}
            max={99}
            value={start}
            onChange={(event) => setStart(Math.min(Number(event.target.value), end - 1))}
          />
        </label>
        <label>
          Fin du zoom : {end} %{' '}
          <input
            type="range"
            min={1}
            max={100}
            value={end}
            onChange={(event) => setEnd(Math.max(Number(event.target.value), start + 1))}
          />
        </label>
        <button
          onClick={() => {
            setStart(0)
            setEnd(100)
          }}
        >
          Réinitialiser le zoom
        </button>
      </div>
      {values.length ? (
        <>
          <p className="text-sm text-neutral-400">
            {new Date(left).toLocaleString()} → {new Date(right).toLocaleString()} · {values.length}{' '}
            mesures · {low.toFixed(1)} à {high.toFixed(1)}
          </p>
          <svg
            viewBox="0 0 1000 160"
            className="h-48 w-full"
            role="img"
            aria-label={`Historique ${metric}, zoom de ${start} à ${end} pour cent`}
          >
            <title>{metric} — valeurs disponibles</title>
            {visible.map((point) =>
              point.value === null ? null : (
                <circle
                  key={point.ts}
                  cx={5 + ((point.ts - left) / Math.max(1, right - left)) * 990}
                  cy={150 - ((point.value - low) / (high - low)) * 140}
                  r="2"
                  fill="#2dd4bf"
                />
              ),
            )}
          </svg>
        </>
      ) : (
        <p className="text-neutral-400">Aucune mesure disponible dans cette fenêtre.</p>
      )}
      <p className="text-xs text-neutral-400">
        Lots de 30 secondes. Moyennes minute sur 7 jours, heure sur 30 jours. Les données absentes
        restent absentes. Le CSV exporte la période entière, indépendamment du zoom.
      </p>
    </section>
  )
}
