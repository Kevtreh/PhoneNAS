import EmptyState from '../components/EmptyState'
import { useState } from 'react'
import type { DemoState } from '../hooks/useDemoState'
const processes = [
  { name: 'phonenas-api', cpu: 1.2, mb: 62 },
  { name: 'nginx', cpu: 0.3, mb: 12 },
  { name: 'demo-worker', cpu: 2.4, mb: 24 },
]
export default function SystemDetails({ model }: { model: DemoState }) {
  const { t, card, cpu } = model
  const [query, setQuery] = useState('')
  const [sort, setSort] = useState('cpu')
  const [target, setTarget] = useState('gateway')
  const rows = processes
    .filter((row) => row.name.includes(query.trim().toLowerCase()))
    .sort((a, b) => (sort === 'cpu' ? b.cpu - a.cpu : b.mb - a.mb))
  return (
    <section className={`${card} space-y-4`}>
      <h2>{t('Détails des capteurs de session mock', 'Mock session sensor details')}</h2>
      <p className="text-sm text-slate-400">
        {t(
          'Même carte CPU animée que la synthèse ; autres valeurs de scénario fixes. Ces détails ne sont pas les séries historiques indépendantes ci-dessus. Données indisponibles jamais remplacées par zéro. Aucun accès sysfs, SMART, ping ou processus réel.',
          'Same animated CPU card as Overview; other scenario values are fixed. These details are not the independent historical series above. Unavailable data is never replaced with zero. No sysfs, SMART, ping or actual process access.',
        )}
      </p>
      <dl className="grid gap-3 text-sm sm:grid-cols-2">
        <div>
          <dt>CPU</dt>
          <dd>
            {cpu}% · 8 {t('cœurs fictifs, chacun', 'synthetic cores, each')} {cpu}% · 1,8 GHz
          </dd>
        </div>
        <div>
          <dt>RAM / swap</dt>
          <dd>
            {t(
              '2,4 / 8 Go utilisés ; 5,6 Go libres ; cache inclus 0,6 Go ; swap indisponible',
              '2.4 / 8 GB used; 5.6 GB free; included cache 0.6 GB; swap unavailable',
            )}
          </dd>
        </div>
        <div>
          <dt>{t('Thermique', 'Thermal')}</dt>
          <dd>
            CPU 42 °C ·{' '}
            {t(
              'batterie 36,4 °C ; autre capteur indisponible',
              'battery 36.4 °C; other sensor unavailable',
            )}
          </dd>
        </div>
        <div>
          <dt>{t('Batterie', 'Battery')}</dt>
          <dd>
            82% · USB-C · {t('en charge', 'charging')} · 4,1 V · 0,8 A ·{' '}
            {t('santé bonne (fictive)', 'health good (synthetic)')}
          </dd>
        </div>
        <div>
          <dt>{t('Volumes', 'Volumes')}</dt>
          <dd>
            {t(
              'Interne : 84/128 Go, 44 Go libres (66%) ; carte SD indisponible ; USB : 12/32 Go, 20 Go libres (38%)',
              'Internal: 84/128 GB, 44 GB free (66%); SD card unavailable; USB: 12/32 GB, 20 GB free (38%)',
            )}
          </dd>
        </div>
        <div>
          <dt>{t('Réseau', 'Network')}</dt>
          <dd>↑ 12,8 Mb/s · ↓ 48,2 Mb/s · Wi-Fi −52 dBm</dd>
        </div>
        <div>
          <dt>Uptime / load 1 / 5 / 15</dt>
          <dd>3j 14h · 0,4 / 0,3 / 0,2 ({t('fixe, fictif', 'fixed, synthetic')})</dd>
        </div>
        <div>
          <dt>USB SMART</dt>
          <dd>
            {t(
              'Indisponible : fournisseur matériel absent de la démo, ni sain ni en panne.',
              'Unavailable: hardware provider absent from demo, neither healthy nor failed.',
            )}
          </dd>
        </div>
        <div>
          <dt>{t('Score de santé fictif', 'Synthetic health score')}</dt>
          <dd>
            94 / 100 = CPU 24/25 + RAM 24/25 + {t('stockage', 'storage')} 23/25 +{' '}
            {t('thermique', 'thermal')} 23/25
          </dd>
        </div>
        <div>
          <dt>{t('Flux', 'Stream')}</dt>
          <dd>
            {t(
              'Timer local des paramètres, pas SSE/WebSocket connecté. Backend réel non exercé.',
              'Local settings timer, no connected SSE/WebSocket. Actual backend not exercised.',
            )}
          </dd>
        </div>
      </dl>
      <label className="block">
        {t('Cible de latence fictive (liste fermée)', 'Synthetic latency target (closed list)')}
        <select
          className="ml-3 rounded border border-slate-700 bg-slate-950 p-2"
          value={target}
          onChange={(e) => setTarget(e.target.value)}
        >
          <option value="gateway">{t('Passerelle fictive', 'Synthetic gateway')}</option>
          <option value="external">{t('Externe fictif', 'Synthetic external')}</option>
          <option value="unavailable">{t('Indisponible', 'Unavailable')}</option>
        </select>
      </label>
      <p>
        {target === 'gateway'
          ? '4 ms'
          : target === 'external'
            ? '28 ms'
            : t('Latence indisponible', 'Latency unavailable')}{' '}
        · {t('aucune requête', 'no request')}
      </p>
      <label>
        {t('Filtrer les processus fictifs', 'Filter synthetic processes')}
        <input
          type="search"
          className="ml-3 rounded border border-slate-700 bg-slate-950 p-2"
          value={query}
          onChange={(e) => setQuery(e.target.value.slice(0, 80))}
        />
      </label>
      <label className="block">
        {t('Trier les processus', 'Sort processes')}
        <select
          className="ml-3 rounded border border-slate-700 bg-slate-950 p-2"
          value={sort}
          onChange={(e) => setSort(e.target.value)}
        >
          <option value="cpu">CPU</option>
          <option value="ram">RAM</option>
        </select>
      </label>
      <table className="w-full text-left text-sm">
        <caption>
          {t('Processus de scénario, pas une liste OS', 'Scenario processes, not an OS list')}
        </caption>
        <thead>
          <tr>
            <th scope="col">{t('Processus', 'Process')}</th>
            <th scope="col">CPU %</th>
            <th scope="col">RAM Mo / MB</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.name}>
              <th scope="row">{row.name}</th>
              <td>{row.cpu}</td>
              <td>{row.mb}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && (
        <EmptyState>{t('Aucun processus correspondant.', 'No matching process.')}</EmptyState>
      )}
    </section>
  )
}
