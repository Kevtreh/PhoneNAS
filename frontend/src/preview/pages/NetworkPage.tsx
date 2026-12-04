import type { DemoState } from '../hooks/useDemoState'
export default function NetworkPage({ model }: { model: DemoState }) {
  const { section, t, act, download, card, button } = model
  return (
    <>
      {section === 'Réseau' && (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            {[
              ['Uplink', 'WAN · 98 Mb/s'],
              [t('Clients DHCP', 'DHCP clients'), '12'],
              ['Hotspot', t('8 sessions actives', '8 active sessions')],
            ].map(([label, value]) => (
              <section key={label} className={card}>
                <p className="text-sm text-slate-400">{label}</p>
                <p className="mt-4 text-xl text-teal-300">{value}</p>
              </section>
            ))}
          </div>
          <section className={card}>
            <h2 className="mb-4">MikroTik · {t('connecteur simulé', 'simulated connector')}</h2>
            <p className="mb-5 text-sm text-slate-500">
              {t(
                'Aucun compte routeur, aucune requête REST, aucune modification hotspot/DNS/NAT.',
                'No router account, no REST request, no hotspot/DNS/NAT changes.',
              )}
            </p>
            {[
              'demo-laptop · 192.0.2.10 · Wi-Fi',
              'demo-tablet · 192.0.2.11 · Wi-Fi',
              'demo-tv · 192.0.2.12 · Ethernet',
            ].map((client) => (
              <p key={client} className="border-t border-slate-800 py-4 text-sm">
                {client}
              </p>
            ))}
            <div className="mt-4 flex flex-wrap gap-2">
              <button
                className={button}
                onClick={() =>
                  act(
                    t(
                      'Voucher fictif : DEMO-24H · aucun accès réel accordé',
                      'Synthetic voucher: DEMO-24H · no actual access granted',
                    ),
                  )
                }
              >
                {t('Créer un voucher fictif', 'Create sample voucher')}
              </button>
              <button
                className={button}
                onClick={() =>
                  download(
                    'rapport-reseau-demo.txt',
                    'PhoneNAS — SYNTHETIC REPORT\n12 DHCP clients\n8 hotspot sessions\nNo real measurements.',
                  )
                }
              >
                {t('Exporter le rapport fictif', 'Export synthetic report')}
              </button>
            </div>
          </section>
        </>
      )}
    </>
  )
}
