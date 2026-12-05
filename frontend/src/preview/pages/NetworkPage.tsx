import ReportsPanel from '../components/ReportsPanel'
import { HotspotWorkspace } from '../network/HotspotPanel'
import { useHotspot } from '../network/useHotspot'
import type { ReportSource } from '../reports/snapshot'
import type { DemoState } from '../hooks/useDemoState'
export default function NetworkPage({ model }: { model: DemoState }) {
  const { section, english, t, act, card } = model
  const hotspot = useHotspot()
  const source: ReportSource = {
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
      <HotspotWorkspace english={english} onEvent={act} model={hotspot} />
      <ReportsPanel english={english} onEvent={act} source={source} />
    </div>
  )
}
