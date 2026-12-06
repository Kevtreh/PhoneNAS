import EmptyState from './EmptyState'
import { useAccess } from '../access/context'
import { useProtectedState } from '../access/useProtectedState'
import PermissionButton from '../access/PermissionButton'
import { useRef, useState } from 'react'
import Overlay from './Overlay'
type Kind = 'backup' | 'cleanup' | 'database'
type Task = { id: number; kind: Kind; time: string; enabled: boolean }
const button =
  'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm hover:border-teal-400 disabled:opacity-40'
export default function TaskPlanner({
  english,
  onEvent,
  blocked = false,
}: {
  blocked?: boolean
  english: boolean
  onEvent: (message: string) => void
}) {
  const t = (fr: string, en: string) => (english ? en : fr)
  const access = useAccess()
  const labels: Record<Kind, string> = {
    backup: t('Sauvegarde fictive', 'Synthetic backup'),
    cleanup: t('Nettoyage fictif', 'Synthetic cleanup'),
    database: t('Optimisation fictive', 'Synthetic optimization'),
  }
  const [tasks, setTasks] = useProtectedState<Task[]>('maintenance.configure', [
    { id: 1, kind: 'backup', time: '03:00', enabled: true },
  ])
  const [creating, setCreating] = useState(false)
  const [kind, setKind] = useState<Kind>('backup')
  const [time, setTime] = useState('03:00')
  const [action, setAction] = useState<{ task: Task; kind: 'run' | 'remove' } | null>(null)
  const [history, setHistory] = useProtectedState<{ id: number; kind: Kind; time: string }[]>(
    'maintenance.execute',
    [],
  )
  const nextId = useRef(2),
    runId = useRef(1)
  const valid =
    /^([01]\d|2[0-3]):[0-5]\d$/.test(time) &&
    !tasks.some((task) => task.kind === kind && task.time === time) &&
    tasks.length < 10
  return (
    <section
      aria-label={t('Planification simulée', 'Simulated scheduling')}
      className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4 sm:p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2>{t('Tâches planifiées fictives', 'Synthetic scheduled tasks')}</h2>
        <PermissionButton
          action="maintenance.configure"
          className={button}
          disabled={tasks.length >= 10}
          onClick={() => setCreating(true)}
        >
          {t('Planifier une tâche', 'Schedule task')}
        </PermissionButton>
      </div>
      <p className="my-4 text-xs text-amber-200">
        {t(
          'Aucun ordonnanceur actif. Horaires quotidiens illustratifs, heure locale du navigateur. Aucun déclenchement automatique, sauvegarde, nettoyage ou accès à la base réel.',
          'No active scheduler. Illustrative daily times in browser local time. No automatic execution, actual backup, cleanup or database access.',
        )}
      </p>
      <ul className="space-y-3">
        {tasks.map((task) => (
          <li
            key={task.id}
            className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 p-4"
          >
            <div>
              <h3 className="text-sm">{labels[task.kind]}</h3>
              <p className="mt-2 text-xs text-slate-400">
                {task.time} · {task.enabled ? t('Activée', 'Enabled') : t('En pause', 'Paused')}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <PermissionButton
                action="maintenance.configure"
                className={button}
                aria-label={`${t('Activer la tâche', 'Enable task')} ${task.id}`}
                aria-pressed={task.enabled}
                onClick={() => {
                  setTasks((rows) =>
                    rows.map((row) =>
                      row.id === task.id ? { ...row, enabled: !row.enabled } : row,
                    ),
                  )
                  onEvent(t('Planification fictive modifiée', 'Synthetic schedule changed'))
                }}
              >
                {task.enabled ? t('Mettre en pause', 'Pause') : t('Activer', 'Enable')}
              </PermissionButton>
              <PermissionButton
                action="maintenance.execute"
                className={button}
                disabled={blocked || !task.enabled}
                aria-label={`${t('Simuler la tâche', 'Simulate task')} ${task.id}`}
                onClick={() => {
                  if (!blocked) setAction({ task, kind: 'run' })
                }}
              >
                {t('Simuler maintenant', 'Simulate now')}
              </PermissionButton>
              <PermissionButton
                action="maintenance.configure"
                className={button}
                aria-label={`${t('Retirer la tâche', 'Remove task')} ${task.id}`}
                onClick={() => setAction({ task, kind: 'remove' })}
              >
                {t('Retirer', 'Remove')}
              </PermissionButton>
            </div>
          </li>
        ))}
      </ul>
      {!tasks.length && (
        <EmptyState>
          {t('Aucune tâche fictive. Ajoutez un exemple.', 'No synthetic tasks. Add a sample.')}
        </EmptyState>
      )}
      <p className="mt-4 text-xs text-slate-500">
        {t(
          '10 tâches maximum, sans doublon type/horaire. Historique limité aux 10 dernières simulations. État réinitialisé au rechargement.',
          'Maximum 10 tasks, no duplicate type/time. History limited to the last 10 simulations. Reload resets state.',
        )}
      </p>
      <h3 className="mb-3 mt-6 text-sm">{t('Historique des simulations', 'Simulation history')}</h3>
      <div
        role="log"
        aria-label={t('Historique des tâches', 'Task history')}
        className="space-y-2 text-xs text-slate-400"
      >
        {history.length ? (
          history.map((row) => (
            <p key={row.id}>
              #{row.id} · {labels[row.kind]} · {row.time} ·{' '}
              {t(
                'Simulation terminée — aucun effet réel',
                'Simulation completed — no actual effect',
              )}
            </p>
          ))
        ) : (
          <EmptyState>{t('Aucune simulation exécutée.', 'No simulations executed.')}</EmptyState>
        )}
      </div>
      {creating && (
        <Overlay
          title={t('Nouvelle tâche fictive', 'New synthetic task')}
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          titleId="task-create-title"
          onClose={() => setCreating(false)}
        >
          <form
            className="space-y-4"
            onSubmit={(event) => {
              event.preventDefault()
              if (!access.require('maintenance.configure')) return
              if (!valid || !Object.prototype.hasOwnProperty.call(labels, kind)) return
              const id = nextId.current++
              setTasks((rows) => [...rows, { id, kind, time, enabled: true }])
              setCreating(false)
              onEvent(t('Tâche fictive ajoutée', 'Synthetic task added'))
            }}
          >
            <label className="block text-sm">
              {t('Type de tâche', 'Task type')}
              <select
                className="mt-2 min-h-11 w-full rounded-lg border border-slate-700 bg-slate-950 p-2"
                value={kind}
                onChange={(event) => setKind(event.target.value as Kind)}
              >
                {(Object.keys(labels) as Kind[]).map((value) => (
                  <option key={value} value={value}>
                    {labels[value]}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm">
              {t('Horaire quotidien illustratif', 'Illustrative daily time')}
              <input
                required
                type="time"
                className="mt-2 min-h-11 w-full rounded-lg border border-slate-700 bg-slate-950 p-2"
                value={time}
                onChange={(event) => setTime(event.target.value)}
              />
            </label>
            {!valid && (
              <p role="status" className="text-xs text-amber-200">
                {t(
                  'Choisissez une heure valide sans doublon (maximum 10 tâches).',
                  'Choose a valid time without duplicates (maximum 10 tasks).',
                )}
              </p>
            )}
            <div className="flex justify-end gap-2">
              <button type="button" className={button} onClick={() => setCreating(false)}>
                {t('Annuler', 'Cancel')}
              </button>
              <PermissionButton action="maintenance.configure" className={button} disabled={!valid}>
                {t('Ajouter la tâche fictive', 'Add synthetic task')}
              </PermissionButton>
            </div>
          </form>
        </Overlay>
      )}
      {action && (
        <Overlay
          title={t('Confirmer la simulation', 'Confirm simulation')}
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          titleId="task-action-title"
          onClose={() => setAction(null)}
        >
          <p className="text-sm">
            {labels[action.task.kind]} · {action.task.time}
          </p>
          <p className="mt-3 text-sm text-slate-400">
            {action.kind === 'remove'
              ? t(
                  'Retirer uniquement cette tâche de la mémoire de démonstration ?',
                  'Remove only this task from demo memory?',
                )
              : t(
                  'Ajouter une réussite synthétique à l’historique ? Aucun fichier ni service ne sera modifié.',
                  'Add a synthetic success to history? No file or service will be modified.',
                )}
          </p>
          <div className="mt-5 flex flex-wrap justify-end gap-2">
            <button className={button} onClick={() => setAction(null)}>
              {t('Annuler', 'Cancel')}
            </button>
            <PermissionButton
              action={action.kind === 'run' ? 'maintenance.execute' : 'maintenance.configure'}
              className={button}
              disabled={action.kind === 'run' && blocked}
              onClick={() => {
                if (action.kind === 'run' && blocked) return
                if (action.kind === 'remove')
                  setTasks((rows) => rows.filter((row) => row.id !== action.task.id))
                else {
                  const id = runId.current++
                  const entry = {
                    id,
                    kind: action.task.kind,
                    time: new Date().toLocaleTimeString(english ? 'en-GB' : 'fr-FR', {
                      hour12: false,
                    }),
                  }
                  setHistory((rows) => [entry, ...rows].slice(0, 10))
                }
                setAction(null)
                onEvent(t('Action de démonstration confirmée', 'Demo action confirmed'))
              }}
            >
              {t('Confirmer', 'Confirm')}
            </PermissionButton>
          </div>
        </Overlay>
      )}
    </section>
  )
}
