import UsageMeter from '../components/UsageMeter'
import MetricChart from '../components/MetricChart'
import type { DemoState } from '../hooks/useDemoState'
export default function OverviewPage({ model }: { model: DemoState }) {
  const { localize, graph, section, events, t, download, card, button, cpu } = model
  return (
    <>
      {section === 'Vue d’ensemble' && (
        <>
          <section
            className={card}
            aria-label={t('Rôle de la synthèse', 'Purpose of the overview')}
          >
            <h2>{t('Synthèse de session simulée', 'Simulated session summary')}</h2>
            <p className="mt-2 text-sm text-slate-400">
              {t(
                'Vue rapide : cartes actuelles de démonstration, santé et événements. Seule la carte CPU est animée par le timer ; la courbe ci-dessous est une illustration fixe. Monitoring sert à comparer des périodes fictives, zoomer et exporter une sélection indépendante, pas à consulter un historique réel de cette session.',
                'Quick view: current demo cards, health and events. Only the CPU card is timer-driven; the chart below is a fixed illustration. Monitoring compares synthetic periods, zooms and exports an independent selection, not actual session history.',
              )}
            </p>
          </section>
          <button
            className={button}
            onClick={() => {
              window.location.hash = 'demo-reports'
              model.setSection('Réseau')
            }}
          >
            {t('Ouvrir les rapports de session', 'Open session reports')}
          </button>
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
                (84 / 128) * 100,
              ],
              [t('Batterie', 'Battery'), '82 %', t('36,4 °C · USB-C', '36.4 °C · USB-C'), 82],
            ].map(([title, value, detail, progress]) => (
              <div className={card} key={title}>
                <p className="text-sm text-slate-400">{title}</p>
                <p className="mt-4 text-2xl font-semibold text-white">{value}</p>
                <UsageMeter label={String(title)} value={Number(progress)} />
                <p className="text-xs text-slate-500">{detail}</p>
              </div>
            ))}
          </div>
          <div className="grid gap-5 xl:grid-cols-3">
            <section className={`${card} xl:col-span-2`}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="font-medium">{t('Activité système', 'System activity')}</h2>
                <button className={button} onClick={() => model.setSection('Monitoring')}>
                  {t('Explorer dans Monitoring', 'Explore in Monitoring')}
                </button>
              </div>
              <p className="mt-2 text-xs text-slate-500">
                {t(
                  'CPU · illustration synthétique fixe, pas un historique collecté. Monitoring propose une exploration distincte.',
                  'CPU · fixed synthetic illustration, not collected history. Monitoring offers a separate exploration.',
                )}
              </p>
              <MetricChart
                points={graph.map((value, index) => ({ index, offsetSeconds: index, value }))}
                max={100}
                unit="%"
                label={t('Courbe CPU simulée', 'Simulated CPU chart')}
                startLabel={t('Échantillon 1', 'Sample 1')}
                endLabel={t('Échantillon 48', 'Sample 48')}
              />
              <details className="mb-4">
                <summary className="cursor-pointer rounded-lg p-3">
                  {t('Tableau de l’illustration CPU', 'CPU illustration table')}
                </summary>
                <div
                  className="max-h-64 overflow-auto"
                  role="region"
                  tabIndex={0}
                  aria-label={t('Valeurs de l’illustration CPU', 'CPU illustration values')}
                >
                  <table className="w-full text-left text-sm">
                    <caption>
                      {t(
                        '48 valeurs fictives fixes, identiques au CSV de cette vue ; indices sans horodatage.',
                        '48 fixed synthetic values, identical to this view’s CSV; indices without timestamps.',
                      )}
                    </caption>
                    <thead>
                      <tr>
                        <th scope="col">{t('Indice', 'Index')}</th>
                        <th scope="col">CPU (%)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {graph.map((value, index) => (
                        <tr key={index}>
                          <th scope="row" className="p-2 font-normal">
                            {index}
                          </th>
                          <td>{value.toFixed(1)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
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
