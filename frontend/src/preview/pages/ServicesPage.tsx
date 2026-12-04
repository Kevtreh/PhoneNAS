import type { DemoState } from '../hooks/useDemoState'
export default function ServicesPage({ model }: { model: DemoState }) {
  const { section, services, setServices, t, act, card, button } = model
  return (
    <>
      {section === 'Services' && (
        <section className={card}>
          <h2 className="mb-4">{t('Services simulés', 'Simulated services')}</h2>
          {services.map((service) => (
            <div
              key={service.name}
              className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-800 py-5"
            >
              <div>
                <strong>{service.name}</strong>
                <p
                  className={`mt-1 text-xs ${service.running ? 'text-teal-300' : 'text-slate-500'}`}
                >
                  {service.running ? t('En cours', 'Running') : t('Arrêté', 'Stopped')}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  className={button}
                  disabled={model.maintenance}
                  onClick={() =>
                    model.runHeavy(() => {
                      setServices((items) =>
                        items.map((item) =>
                          item.name === service.name ? { ...item, running: !item.running } : item,
                        ),
                      )
                      act(
                        t(
                          'État du service modifié en simulation',
                          'Service state changed in simulation',
                        ),
                      )
                    })
                  }
                >
                  {service.running ? t('Arrêter', 'Stop') : t('Démarrer', 'Start')}
                </button>
                <button
                  className={button}
                  disabled={model.maintenance || !service.running}
                  onClick={() =>
                    model.runHeavy(() =>
                      act(t('Redémarrage simulé terminé', 'Simulated restart completed')),
                    )
                  }
                >
                  {t('Redémarrer', 'Restart')}
                </button>
                <button
                  className={button}
                  onClick={() => act(`${service.name} · INFO · demo ready · 200 OK`)}
                >
                  Logs
                </button>
              </div>
            </div>
          ))}
        </section>
      )}
    </>
  )
}
