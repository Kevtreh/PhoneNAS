import PermissionButton from '../access/PermissionButton'
import { useProtectedState } from '../access/useProtectedState'
import type { DemoState } from '../hooks/useDemoState'
export default function HealthPanel({ model }: { model: DemoState }) {
  const { t, card, button } = model
  const [checks, setChecks] = useProtectedState<
    Record<string, { fault: boolean; attempts: number; permanent: boolean }>
  >('services.control', {})
  return (
    <section className={`${card} mt-5`}>
      <h2>
        {t('Healthchecks et réparation bornée mock', 'Mock health checks and bounded repair')}
      </h2>
      <p className="my-3 text-sm text-slate-400">
        {t(
          'Chaque clic avance un cycle fictif : au plus 3 réparations par incident, aucune boucle ni commande. Panne transitoire : réparation au deuxième cycle ; panne permanente : abandon automatique au troisième. Réinitialiser démarre explicitement un nouvel incident.',
          'Each click advances a synthetic cycle: at most 3 repairs per incident, no loop or command. Transient fault: repaired on cycle two; permanent fault: stops retrying after three. Reset explicitly begins a new incident.',
        )}
      </p>
      {model.services.map((service) => {
        const check = checks[service.name] ?? { fault: false, attempts: 0, permanent: false }
        return (
          <article
            key={service.name}
            className="my-3 space-y-3 border-t border-slate-800 py-3"
            aria-label={`${t('Santé', 'Health')} ${service.name}`}
          >
            <h3>
              {t('Santé', 'Health')} · {service.name}
            </h3>
            <p aria-live="polite">
              {check.fault
                ? check.attempts >= 3
                  ? t('Échec définitif du scénario', 'Scenario permanently failed')
                  : t('Panne détectée', 'Fault detected')
                : service.running
                  ? t('Sain (fictif)', 'Healthy (synthetic)')
                  : t('Arrêté, non évalué', 'Stopped, not checked')}{' '}
              · {check.attempts}/3
            </p>
            <div className="flex flex-wrap gap-2">
              {([false, true] as const).map((permanent) => (
                <PermissionButton
                  key={String(permanent)}
                  action="services.control"
                  className={button}
                  disabled={model.maintenance}
                  onClick={() =>
                    model.runHeavy(() => {
                      setChecks((rows) => ({
                        ...rows,
                        [service.name]: { fault: true, attempts: 0, permanent },
                      }))
                      model.setServices((rows) =>
                        rows.map((row) =>
                          row.name === service.name ? { ...row, running: false } : row,
                        ),
                      )
                    })
                  }
                >
                  {permanent
                    ? t('Panne permanente', 'Permanent fault')
                    : t('Panne transitoire / réinitialiser', 'Transient fault / reset')}
                </PermissionButton>
              ))}
              <PermissionButton
                action="services.control"
                className={button}
                disabled={model.maintenance || !check.fault || check.attempts >= 3}
                onClick={() =>
                  model.runHeavy(() => {
                    if (!check.fault || check.attempts >= 3) return
                    const attempts = check.attempts + 1
                    const recovered = !check.permanent && attempts >= 2
                    setChecks((rows) => ({
                      ...rows,
                      [service.name]: { ...check, attempts, fault: !recovered },
                    }))
                    if (recovered)
                      model.setServices((rows) =>
                        rows.map((row) =>
                          row.name === service.name ? { ...row, running: true } : row,
                        ),
                      )
                    model.act(
                      t('Cycle de réparation mock enregistré', 'Mock repair cycle recorded'),
                    )
                  })
                }
              >
                {t('Avancer healthcheck + réparation', 'Advance health check + repair')}
              </PermissionButton>
            </div>
          </article>
        )
      })}
    </section>
  )
}
