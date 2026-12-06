import LoadScenario from '../monitoring/LoadScenario'
import ReportsPanel from '../components/ReportsPanel'
import { HotspotWorkspace } from '../network/HotspotPanel'
import { useHotspot } from '../network/useHotspot'
import type { ReportSource } from '../reports/snapshot'
import type { DemoState } from '../hooks/useDemoState'
export default function NetworkPage({ model }: { model: DemoState }) {
  const { section, english, t, act, card } = model

  const hotspot = useHotspot()
  const source: ReportSource = {
    cpuCurrent: model.cpu,
    temperatureCurrent: 36.4,
    storageCurrent: 66,
    servicesRunning: model.services.filter((row) => row.running).length,
    servicesTotal: model.services.length,
    alertsOpen: model.alerts.filter((row) => !row.resolved && !row.acknowledged).length,
    alertsAcknowledged: model.alerts.filter((row) => !row.resolved && row.acknowledged).length,
    alertsResolved: model.alerts.filter((row) => row.resolved).length,
    criticalOpen: model.alerts.filter((row) => !row.resolved && row.severity === 'critical').length,
    backups: model.backups,
    maintenance: model.maintenance,
    hotspotActive: hotspot.sessions.filter((row) => row.active).length,
    hotspotTotal: hotspot.sessions.length,
    subscribersActive: hotspot.subscribers.filter((row) => row.enabled).length,
    vouchersAvailable: hotspot.vouchers.filter((row) => !row.revoked).length,
    trafficMb: hotspot.sessions.reduce((sum, row) => sum + row.megabytes, 0),
  }
  return (
    <div hidden={section !== 'Réseau'} className="space-y-5">
      <section className={card}>
        <h2 className="mb-4">MikroTik · {t('connecteur simulé', 'simulated connector')}</h2>
        <p className="text-sm text-slate-500">
          {t(
            'Aucun compte routeur, aucune requête REST, aucune modification hotspot/DNS/NAT.',
            'No router account, no REST request, no hotspot/DNS/NAT changes.',
          )}
        </p>
        <div className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
          <p>Uplink : WAN · 98 Mb/s</p>
          <p>{t('12 clients DHCP fictifs', '12 synthetic DHCP clients')}</p>
        </div>
      </section>
      <LoadScenario english={english}>
        <HotspotWorkspace english={english} onEvent={act} model={hotspot} />
      </LoadScenario>
      <section className={card}>
        <h2>{t('Trafic temporel fictif hotspot', 'Synthetic hotspot traffic over time')}</h2>
        <p>
          {t(
            '6 intervalles fixes de 10 min, indépendants des compteurs de session ; aucun routeur interrogé.',
            '6 fixed 10-minute intervals, independent of session counters; no router queried.',
          )}
        </p>
        <table className="mt-3 w-full text-left">
          <caption>{t('Trafic de scénario (Mo)', 'Scenario traffic (MB)')}</caption>
          <thead>
            <tr>
              <th scope="col">T0 (min)</th>
              <th scope="col">Mo / MB</th>
            </tr>
          </thead>
          <tbody>
            {[12, 24, 18, 32, 28, 16].map((value, index) => (
              <tr key={index}>
                <th scope="row">{(index - 5) * 10}</th>
                <td>{value}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-3 text-xs text-amber-200">
          {t(
            'Connecteur réel indisponible : aucun fournisseur routeur dans cette démo. Les boutons de lecture ci-dessus simulent un timeout et un retry ; ils ne connectent pas un routeur.',
            'Actual connector unavailable: no router provider in this demo. Read controls above simulate a timeout and retry; they do not connect a router.',
          )}
        </p>
      </section>
      <div id="demo-reports" tabIndex={-1}>
        <ReportsPanel english={english} onEvent={act} source={source} />
      </div>
    </div>
  )
}
