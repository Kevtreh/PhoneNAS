import PermissionButton from '../access/PermissionButton'
import CleanupPanel from '../components/CleanupPanel'
import DiagnosticPanel from '../components/DiagnosticPanel'
import TaskPlanner from '../components/TaskPlanner'
import type { DemoState } from '../hooks/useDemoState'
export default function MaintenancePage({ model }: { model: DemoState }) {
  const { section, maintenance, setMaintenance, profile, setProfile, t, act, card, button } = model
  return (
    <div hidden={section !== 'Maintenance'} className="space-y-5">
      <section className={card}>
        <h2>{t('Maintenance et optimisation', 'Maintenance & optimization')}</h2>
        <label className="my-5 flex flex-wrap items-center gap-4 text-sm">
          {t('Profil énergétique', 'Energy profile')}
          <select
            className="rounded-lg border border-slate-700 bg-slate-950 p-2"
            disabled={!model.access.can('maintenance.configure')}
            value={profile}
            onChange={(e) => {
              if (!model.access.require('maintenance.configure')) return
              setProfile(e.target.value)
              act(t('Profil simulé appliqué', 'Simulated profile applied'))
            }}
          >
            {['Performance', 'Équilibré', 'Éco'].map((p) => (
              <option key={p} value={p}>
                {p === 'Équilibré' ? t('Équilibré', 'Balanced') : p === 'Éco' ? t('Éco', 'Eco') : p}
              </option>
            ))}
          </select>
        </label>
        <div className="flex flex-wrap gap-3">
          <PermissionButton
            action="maintenance.execute"
            className={button}
            onClick={() => {
              setMaintenance(!maintenance)
              act(t('Mode maintenance fictif modifié', 'Synthetic maintenance mode changed'))
            }}
          >
            {t('Maintenance', 'Maintenance')} : {maintenance ? 'ON' : 'OFF'}
          </PermissionButton>

          <PermissionButton
            action="maintenance.execute"
            className={button}
            disabled={maintenance}
            onClick={() =>
              model.runHeavy(() =>
                act(
                  t(
                    'Optimisation SQLite simulée terminée',
                    'Simulated SQLite optimization completed',
                  ),
                ),
              )
            }
          >
            {t('Optimiser la base', 'Optimize database')}
          </PermissionButton>
        </div>
        <p className="mt-6 text-xs text-slate-500">
          {t(
            'État conservé uniquement en mémoire. Recharger la page réinitialise la démonstration.',
            'State is in memory only. Reload to reset the demonstration.',
          )}
        </p>
      </section>
      <CleanupPanel english={model.english} blocked={maintenance} onEvent={act} />
      <TaskPlanner english={model.english} blocked={maintenance} onEvent={act} />
      <DiagnosticPanel english={model.english} />
    </div>
  )
}
