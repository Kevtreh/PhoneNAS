import ReportsPanel from '../components/ReportsPanel'
import HotspotPanel from '../network/HotspotPanel'
import type { DemoState } from '../hooks/useDemoState'
export default function NetworkPage({ model }: { model: DemoState }) {
  const { section, english, t, act, card } = model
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
      <HotspotPanel english={english} onEvent={act} />
      <p className="text-xs text-slate-500">
        {t(
          'Le rapport ci-dessous est un exemple hebdomadaire fixe, pas un export en direct des modifications du bac à sable.',
          'The report below is a fixed weekly sample, not a live export of sandbox changes.',
        )}
      </p>
      <ReportsPanel english={english} onEvent={act} />
    </div>
  )
}
