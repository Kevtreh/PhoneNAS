import type { DemoState } from '../hooks/useDemoState'
export default function MaintenancePage({ model }: { model: DemoState }) {
  const { section, maintenance, setMaintenance, profile, setProfile, t, act, card, button } = model
  return (
    <>
      {section === 'Maintenance' && (
        <section className={card}>
          <h2>{t('Maintenance et optimisation', 'Maintenance & optimization')}</h2>
          <label className="my-5 flex flex-wrap items-center gap-4 text-sm">
            {t('Profil énergétique', 'Energy profile')}
            <select
              className="rounded-lg border border-slate-700 bg-slate-950 p-2"
              value={profile}
              onChange={(e) => {
                setProfile(e.target.value)
                act(t('Profil simulé appliqué', 'Simulated profile applied'))
              }}
            >
              {['Performance', 'Équilibré', 'Éco'].map((p) => (
                <option key={p} value={p}>
                  {p === 'Équilibré'
                    ? t('Équilibré', 'Balanced')
                    : p === 'Éco'
                      ? t('Éco', 'Eco')
                      : p}
                </option>
              ))}
            </select>
          </label>
          <div className="flex flex-wrap gap-3">
            <button
              className={button}
              onClick={() => {
                setMaintenance(!maintenance)
                act(t('Mode maintenance fictif modifié', 'Synthetic maintenance mode changed'))
              }}
            >
              {t('Maintenance', 'Maintenance')} : {maintenance ? 'ON' : 'OFF'}
            </button>
            <button
              className={button}
              onClick={() =>
                act(
                  t(
                    'Aperçu nettoyage : 124 Mo de caches fictifs. Aucune suppression.',
                    'Cleanup preview: 124 MB synthetic cache. Nothing deleted.',
                  ),
                )
              }
            >
              {t('Aperçu nettoyage', 'Preview cleanup')}
            </button>
            <button
              className={button}
              onClick={() =>
                act(
                  t(
                    'Optimisation SQLite simulée terminée',
                    'Simulated SQLite optimization completed',
                  ),
                )
              }
            >
              {t('Optimiser la base', 'Optimize database')}
            </button>
            <button
              className={button}
              onClick={() =>
                act(
                  t(
                    'Tâche fictive planifiée : sauvegarde quotidienne à 03:00',
                    'Synthetic task scheduled: daily backup at 03:00',
                  ),
                )
              }
            >
              {t('Planifier une tâche', 'Schedule task')}
            </button>
          </div>
          <p className="mt-6 text-xs text-slate-500">
            {t(
              'État conservé uniquement en mémoire. Recharger la page réinitialise la démonstration.',
              'State is in memory only. Reload to reset the demonstration.',
            )}
          </p>
        </section>
      )}
    </>
  )
}
