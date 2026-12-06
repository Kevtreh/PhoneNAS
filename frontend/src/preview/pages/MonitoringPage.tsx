import SystemDetails from '../monitoring/SystemDetails'
import LoadScenario from '../monitoring/LoadScenario'
import { useState } from 'react'
import {
  metrics,
  periods,
  sampleSeries,
  segments,
  seriesCsv,
  summarize,
  type Metric,
  type Period,
} from '../monitoring/series'
import type { DemoState } from '../hooks/useDemoState'
export default function MonitoringPage({ model }: { model: DemoState }) {
  const { section, english, t, card, button, download } = model
  const [metric, setMetric] = useState<Metric>('cpu')
  const [period, setPeriod] = useState<Period>('24h')
  const [size, setSize] = useState(48)
  const [start, setStart] = useState(0)
  const [missing, setMissing] = useState(false)
  const [table, setTable] = useState(false)
  const metadata = metrics[metric]
  const label = english ? metadata.en : metadata.fr
  const points = sampleSeries(metric, period, missing).slice(start, start + size)
  const stats = summarize(points)
  const periodLabel = (value: Period) =>
    value === '7d'
      ? t('7 j', '7 d')
      : value === '30d'
        ? t('30 j', '30 d')
        : value === '1h'
          ? '1 h'
          : '24 h'
  const valueLabel = (value: number | null) =>
    value === null
      ? t('Indisponible', 'Unavailable')
      : `${value.toLocaleString(english ? 'en-GB' : 'fr-FR')} ${metadata.unit}`
  const x = (index: number) => ((index - start) * 600) / Math.max(1, points.length - 1)
  const y = (value: number) => 160 - (value / metadata.max) * 140
  return (
    <div hidden={section !== 'Monitoring'} className="space-y-5">
      <section className={card}>
        <h2>{t('Exploration des métriques fictives', 'Explore synthetic metrics')}</h2>
        <p className="my-4 text-sm text-slate-400">
          {t(
            '48 points déterministes par métrique et période, pas de capteur ni d’historique réel. Les temps sont relatifs à un instant fictif T0, pas à la date actuelle. Le timer des paramètres anime la synthèse, pas ces échantillons fixes.',
            '48 deterministic points per metric and period, no sensor or actual history. Times are relative to a synthetic T0, not the current date. The settings timer animates the overview, not these fixed samples.',
          )}
        </p>
        <p className="mb-4 text-sm text-slate-400">
          {t(
            'À la différence de la Vue d’ensemble (synthèse de session), cette page explore un jeu fixe indépendant. Sa dernière valeur n’est pas la carte CPU actuelle ; changer la période ne change pas la synthèse.',
            'Unlike Overview (session summary), this page explores an independent fixed dataset. Its last value is not the current CPU card; changing period does not change the overview.',
          )}
        </p>
        <button className={`${button} mb-4`} onClick={() => model.setSection('Vue d’ensemble')}>
          {t('Revenir à la Vue d’ensemble', 'Back to Overview')}
        </button>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm">
            {t('Métrique à explorer', 'Metric to explore')}
            <select
              className="mt-2 min-h-11 w-full rounded-lg border border-slate-700 bg-slate-950 p-2"
              value={metric}
              onChange={(event) => setMetric(event.target.value as Metric)}
            >
              {(Object.keys(metrics) as Metric[]).map((key) => (
                <option key={key} value={key}>
                  {english ? metrics[key].en : metrics[key].fr}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            {t('Période fictive', 'Synthetic period')}
            <select
              className="mt-2 min-h-11 w-full rounded-lg border border-slate-700 bg-slate-950 p-2"
              value={period}
              onChange={(event) => setPeriod(event.target.value as Period)}
            >
              {(Object.keys(periods) as Period[]).map((key) => (
                <option key={key} value={key}>
                  {periodLabel(key)}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="my-5 grid gap-3 sm:grid-cols-2">
          <label className="text-sm">
            {t('Fenêtre de zoom (points)', 'Zoom window (points)')}
            <select
              className="mt-2 min-h-11 w-full rounded-lg border border-slate-700 bg-slate-950 p-2"
              value={size}
              onChange={(event) => {
                const next = Number(event.target.value)
                setSize(next)
                setStart((value) => Math.min(value, 48 - next))
              }}
            >
              {[48, 24, 12].map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            {t('Premier point affiché', 'First displayed point')} : {start + 1}
            <input
              className="mt-4 block min-h-6 w-full"
              type="range"
              min={0}
              max={48 - size}
              step={1}
              disabled={size === 48}
              value={start}
              onChange={(event) => setStart(Number(event.target.value))}
            />
          </label>
        </div>
        <label className="flex min-h-11 items-center gap-3 text-sm">
          <input
            type="checkbox"
            checked={missing}
            onChange={(event) => setMissing(event.target.checked)}
          />
          {t('Simuler un capteur indisponible', 'Simulate unavailable sensor')}
        </label>
        <p className="mt-2 text-xs text-amber-200">
          {t(
            'Température : lacunes fictives intégrées. Aucun zéro substitué, aucune ligne tracée à travers une lacune.',
            'Temperature: built-in synthetic gaps. No substituted zero, no line drawn across a gap.',
          )}
        </p>
      </section>
      <LoadScenario english={english}>
        <section className={card} aria-label={t('Analyse de la sélection', 'Selection analysis')}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2>
              {label} · {periodLabel(period)}
            </h2>
            <button
              className={button}
              onClick={() =>
                download(
                  `monitoring-${metric}-${period}-demo.csv`,
                  seriesCsv(metric, period, points),
                  'text/csv',
                )
              }
            >
              {t('Exporter la sélection CSV', 'Export selection CSV')}
            </button>
          </div>
          <p className="mt-3 text-xs text-slate-400">
            {t('Points affichés', 'Displayed points')} : {start + 1}–{start + points.length} / 48 ·{' '}
            {t('Valeurs disponibles', 'Available values')} : {stats.available} / {points.length}
          </p>
          <dl className="my-5 grid gap-3 sm:grid-cols-3">
            {[
              [t('Minimum', 'Minimum'), stats.min],
              [t('Moyenne', 'Mean'), stats.mean],
              [t('Maximum', 'Maximum'), stats.max],
            ].map(([title, value]) => (
              <div key={String(title)} className="rounded-lg border border-slate-800 p-3">
                <dt className="text-xs text-slate-400">{title}</dt>
                <dd className="mt-2 text-lg text-teal-300">{valueLabel(value as number | null)}</dd>
              </div>
            ))}
          </dl>
          {stats.available ? (
            <svg
              viewBox="0 0 640 200"
              role="img"
              aria-label={`${t('Courbe fictive', 'Synthetic chart')} · ${label} · ${periodLabel(period)}`}
              className="my-5 w-full"
            >
              <title>
                {label} · {metadata.unit}
              </title>
              <desc>
                {t(
                  'Résumé chiffré et tableau alternatif disponibles sous le graphique.',
                  'Numeric summary and alternative table available below the chart.',
                )}
              </desc>
              {[0, metadata.max / 2, metadata.max].map((value) => (
                <g key={value}>
                  <line x1={30} x2={630} y1={y(value)} y2={y(value)} stroke="#64748b" />
                  <text x={0} y={y(value) + 4} fontSize={10} fill="currentColor">
                    {value}
                  </text>
                </g>
              ))}
              {segments(points).map((group, index) => (
                <g key={index}>
                  <polyline
                    points={group
                      .map((point) => `${30 + x(point.index)},${y(point.value!)}`)
                      .join(' ')}
                    stroke="#0d9488"
                    strokeWidth={2.5}
                    fill="none"
                  />
                  {group.map((point) => (
                    <circle
                      key={point.index}
                      cx={30 + x(point.index)}
                      cy={y(point.value!)}
                      r={2.5}
                      fill="#0d9488"
                    />
                  ))}
                </g>
              ))}
              <text x={30} y={190} fontSize={11} fill="currentColor">
                T0 {points[0].offsetSeconds} s
              </text>
              <text x={630} y={190} textAnchor="end" fontSize={11} fill="currentColor">
                T0 {points[points.length - 1].offsetSeconds} s
              </text>
            </svg>
          ) : (
            <p
              role="status"
              className="my-6 rounded-lg border border-amber-700 p-4 text-sm text-amber-200"
            >
              {t(
                'Aucune valeur disponible dans ce scénario. Les statistiques sont indisponibles, pas égales à zéro.',
                'No values available in this scenario. Statistics are unavailable, not zero.',
              )}
            </p>
          )}
          <button
            className={button}
            aria-expanded={table}
            aria-controls="monitoring-sample-table"
            onClick={() => setTable((value) => !value)}
          >
            {table
              ? t('Masquer le tableau', 'Hide table')
              : t('Afficher le tableau accessible', 'Show accessible table')}
          </button>
          {table && (
            <div
              id="monitoring-sample-table"
              className="mt-4 max-h-80 overflow-auto"
              tabIndex={0}
              role="region"
              aria-label={t('Tableau des échantillons', 'Sample table')}
            >
              <table className="w-full text-left text-sm">
                <caption className="mb-3 text-left text-xs text-slate-400">
                  {label} ·{' '}
                  {t(
                    'Sélection identique au CSV, temps relatifs en secondes.',
                    'Same selection as CSV, relative times in seconds.',
                  )}
                </caption>
                <thead>
                  <tr>
                    <th scope="col" className="p-2">
                      #
                    </th>
                    <th scope="col" className="p-2">
                      T0 (s)
                    </th>
                    <th scope="col" className="p-2">
                      {t('Valeur', 'Value')} ({metadata.unit})
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {points.map((point) => (
                    <tr key={point.index} className="border-t border-slate-800">
                      <th scope="row" className="p-2 font-normal">
                        {point.index + 1}
                      </th>
                      <td className="p-2">{point.offsetSeconds}</td>
                      <td className="p-2">{valueLabel(point.value)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="mt-4 text-xs text-slate-500">
            {t(
              'CSV : uniquement la sélection, unités définies par la métrique, cellules vides et statut unavailable pour les lacunes. Aucun champ saisi ni identifiant personnel exporté.',
              'CSV: selection only, units defined by metric, empty cells and unavailable status for gaps. No entered field or personal identifier exported.',
            )}
          </p>
        </section>
      </LoadScenario>
      <SystemDetails model={model} />
    </div>
  )
}
