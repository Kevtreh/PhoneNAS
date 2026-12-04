import type { DemoState } from '../hooks/useDemoState'
export default function OverviewPage({ model }: { model: DemoState }) {
  const { localize, graph, section, period, setPeriod, events, t, download, card, button, cpu } =
    model
  return (
    <>
      {(section === 'Vue d’ensemble' || section === 'Monitoring') && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[
              [
                t('Processeur', 'CPU'),
                `${cpu} %`,
                t('8 cœurs · 1,8 GHz', '8 cores · 1.8 GHz'),
                cpu,
              ],
              [
                t('Mémoire', 'Memory'),
                t('2,4 / 8 Go', '2.4 / 8 GB'),
                t('30 % utilisés', '30% used'),
                30,
              ],
              [
                t('Stockage', 'Storage'),
                t('84 / 128 Go', '84 / 128 GB'),
                t('44 Go disponibles', '44 GB available'),
                66,
              ],
              [t('Batterie', 'Battery'), '82 %', t('36,4 °C · USB-C', '36.4 °C · USB-C'), 82],
            ].map(([title, value, detail, progress]) => (
              <div className={card} key={title}>
                <p className="text-sm text-slate-400">{title}</p>
                <p className="mt-4 text-2xl font-semibold text-white">{value}</p>
                <div className="my-4 h-1.5 rounded-full bg-slate-800">
                  <svg viewBox="0 0 100 4" className="h-full w-full" aria-hidden="true">
                    <rect width={Number(progress)} height="4" rx="2" fill="#2dd4bf" />
                  </svg>
                </div>
                <p className="text-xs text-slate-500">{detail}</p>
              </div>
            ))}
          </div>
          <div className="grid gap-5 xl:grid-cols-3">
            <section className={`${card} xl:col-span-2`}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="font-medium">{t('Activité système', 'System activity')}</h2>
                <div className="flex gap-1">
                  {['1 h', '24 h', '7 j', '30 j'].map((value) => (
                    <button
                      className={`${button} ${period === value ? 'text-teal-300' : ''}`}
                      key={
                        value === '7 j'
                          ? t('7 j', '7 d')
                          : value === '30 j'
                            ? t('30 j', '30 d')
                            : value
                      }
                      onClick={() => setPeriod(value)}
                    >
                      {value === '7 j'
                        ? t('7 j', '7 d')
                        : value === '30 j'
                          ? t('30 j', '30 d')
                          : value}
                    </button>
                  ))}
                </div>
              </div>
              <p className="mt-2 text-xs text-slate-500">
                CPU ·{' '}
                {period === '7 j'
                  ? t('7 j', '7 d')
                  : period === '30 j'
                    ? t('30 j', '30 d')
                    : period}{' '}
                · {t('historique synthétique', 'synthetic history')}
              </p>
              <svg
                viewBox="0 0 600 180"
                role="img"
                aria-label={t('Courbe CPU simulée', 'Simulated CPU chart')}
                className="my-6 w-full"
              >
                <defs>
                  <linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#2dd4bf" stopOpacity=".3" />
                    <stop offset="100%" stopColor="#2dd4bf" stopOpacity="0" />
                  </linearGradient>
                </defs>
                {[30, 80, 130, 175].map((y) => (
                  <line key={y} x1="0" y1={y} x2="600" y2={y} stroke="#1e293b" />
                ))}
                <path
                  d={`M0,180 ${graph.map((v, i) => `L${(i * 600) / 47},${170 - v * (period === '1 h' ? 2 : 2.6)}`).join(' ')} L600,180Z`}
                  fill="url(#area)"
                />
                <polyline
                  points={graph
                    .map((v, i) => `${(i * 600) / 47},${170 - v * (period === '1 h' ? 2 : 2.6)}`)
                    .join(' ')}
                  fill="none"
                  stroke="#2dd4bf"
                  strokeWidth="2.5"
                />
              </svg>
              <button
                className={button}
                onClick={() =>
                  download(
                    'metriques-demo.csv',
                    'index,cpu_percent\n' + graph.map((v, i) => `${i},${v.toFixed(1)}`).join('\n'),
                    'text/csv',
                  )
                }
              >
                {t('Exporter CSV', 'Export CSV')}
              </button>
            </section>
            <section className={card}>
              <h2>{t('Santé du système', 'System health')}</h2>
              <div className="mx-auto my-7 flex h-36 w-36 flex-col items-center justify-center rounded-full border-[9px] border-teal-400/70">
                <strong className="text-4xl text-white">
                  94<span className="text-base text-slate-500">/100</span>
                </strong>
                <span className="mt-1 text-xs text-teal-300">
                  {t('Optimal · fictif', 'Optimal · synthetic')}
                </span>
              </div>
              <p className="border-t border-slate-800 pt-4 text-sm text-slate-400">
                {t('↑ 12,8 Mb/s ↓ 48,2 Mb/s', '↑ 12.8 Mb/s ↓ 48.2 Mb/s')}
              </p>
              <p className="mt-3 text-xs text-slate-500">
                {t(
                  'Disponibilité simulée : 3 j 14 h. Ce compteur ne prouve aucune stabilité réelle.',
                  'Simulated uptime: 3d 14h. This is not evidence of real stability.',
                )}
              </p>
            </section>
          </div>
          <section className={card}>
            <h2 className="mb-4">{t('Activité récente', 'Recent activity')}</h2>
            {events.slice(0, 5).map((event, i) => (
              <p
                key={`${localize(event)}-${i}`}
                className="border-t border-slate-800 py-3 text-sm text-slate-400"
              >
                <span className="mr-3 text-teal-400">●</span>
                {localize(event)}
              </p>
            ))}
          </section>
        </>
      )}
    </>
  )
}
