import type { DemoState } from '../hooks/useDemoState'
export default function AlertsPage({ model }: { model: DemoState }) {
  const { section, localize, alerts, setAlerts, t, act, card, button } = model
  return (
    <>
      {section === 'Alertes' && (
        <section className={card}>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h2>{t('Centre de notifications', 'Notification center')}</h2>
            <button
              className={button}
              onClick={() => {
                setAlerts((items) => [
                  {
                    title: t('Alerte de test', 'Test alert'),
                    detail: t(
                      'Canaux Telegram / e-mail / ntfy / SMS simulés',
                      'Simulated Telegram / email / ntfy / SMS channels',
                    ),
                    acknowledged: false,
                  },
                  ...items.slice(0, 49),
                ])
                act(
                  t(
                    'Notification simulée, aucun message envoyé',
                    'Notification simulated, no message sent',
                  ),
                )
              }}
            >
              {t('Tester une alerte', 'Test alert')}
            </button>
          </div>
          <p className="mb-4 text-xs text-slate-500">
            {t(
              'Historique fictif limité aux 50 dernières alertes.',
              'Synthetic history limited to the last 50 alerts.',
            )}
          </p>
          {alerts.map((alert, i) => (
            <div
              key={i}
              className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 py-5"
            >
              <div>
                <p>{localize(alert.title)}</p>
                <p className="mt-1 text-xs text-slate-500">{localize(alert.detail)}</p>
              </div>
              <button
                className={button}
                disabled={alert.acknowledged}
                onClick={() =>
                  setAlerts((items) =>
                    items.map((item, j) => (i === j ? { ...item, acknowledged: true } : item)),
                  )
                }
              >
                {alert.acknowledged
                  ? t('Acquittée', 'Acknowledged')
                  : t('Acquitter', 'Acknowledge')}
              </button>
            </div>
          ))}
        </section>
      )}
    </>
  )
}
