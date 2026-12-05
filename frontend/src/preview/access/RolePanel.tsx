import { useState } from 'react'
import { useAccess } from './context'
import { policy, roles, type Action, type Role } from './policy'
export default function RolePanel({ english }: { english: boolean }) {
  const t = (fr: string, en: string) => (english ? en : fr)
  const access = useAccess()
  const [action, setAction] = useState<Action>('services.control')
  const [tested, setTested] = useState<Role | null>(null)
  const label = (role: Role) =>
    role === 'admin'
      ? t('Administrateur', 'Administrator')
      : role === 'operator'
        ? t('Opérateur', 'Operator')
        : t('Lecteur', 'Reader')
  return (
    <section
      aria-label={t('Permissions simulées', 'Simulated permissions')}
      className="rounded-xl border border-slate-700 bg-slate-900/60 p-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <label className="text-sm">
          {t('Rôle de démonstration', 'Demo role')}
          <select
            className="ml-3 min-h-11 rounded-lg border border-slate-700 bg-slate-950 p-2"
            value={access.role}
            onChange={(event) => {
              setTested(null)
              access.setRole(event.target.value as Role)
            }}
          >
            {roles.map((role) => (
              <option key={role} value={role}>
                {label(role)}
              </option>
            ))}
          </select>
        </label>
        <strong className="text-xs text-amber-200">
          {t(
            'Simulation UI — ne valide pas le RBAC serveur',
            'UI simulation — does not validate server RBAC',
          )}
        </strong>
      </div>
      <p className="mt-3 text-xs text-slate-400">
        {t(
          'Tout le monde peut changer ce rôle fictif : aucune connexion ni sécurité réelle. Lecteur : consultation, langue/thème, exports et rapports locaux. Opérateur : actions métier. Administrateur : configuration des règles, tâches, sécurité et préférences. Les confirmations revérifient le rôle courant.',
          'Anyone can switch this synthetic role: no actual login or security. Reader: viewing, language/theme, exports and local reports. Operator: business actions. Administrator: rules, tasks, security and preferences configuration. Confirmations recheck the current role.',
        )}
      </p>
      <details className="mt-3 text-xs">
        <summary className="cursor-pointer">
          {t('Matrice et test de refus sans effet', 'Matrix and no-effect denial test')}
        </summary>
        <ul className="my-3 space-y-1">
          {(Object.keys(policy) as Action[]).map((key) => (
            <li key={key}>
              {key} ·{' '}
              {policy[key] === 'admin'
                ? label('admin')
                : `${label('operator')} / ${label('admin')}`}
            </li>
          ))}
        </ul>
        <label>
          {t('Action à vérifier', 'Action to check')}
          <select
            value={action}
            className="ml-2 min-h-11 max-w-full rounded-lg border border-slate-700 bg-slate-950 p-2"
            onChange={(event) => {
              access.clear()
              setTested(null)
              setAction(event.target.value as Action)
            }}
          >
            {(Object.keys(policy) as Action[]).map((key) => (
              <option key={key} value={key}>
                {key}
              </option>
            ))}
          </select>
        </label>
        <button
          className="ml-2 mt-2 min-h-11 rounded-lg border border-slate-700 px-3"
          onClick={() => {
            access.clear()
            access.require(action)
            setTested(access.role)
          }}
        >
          {t('Vérifier sans exécuter', 'Check without executing')}
        </button>
        {tested === access.role && !access.denied && (
          <p role="status" className="mt-3 text-teal-300">
            {t(
              'Autorisé dans la simulation, aucune action exécutée.',
              'Allowed in simulation, no action executed.',
            )}
          </p>
        )}
      </details>
      {access.denied && (
        <div
          role="alert"
          className="mt-3 flex flex-wrap items-center justify-between gap-2 text-sm text-amber-200"
        >
          <p>
            {t(
              'Refus simulé : rôle insuffisant. Aucun changement autorisé pour',
              'Simulated denial: insufficient role. No change authorized for',
            )}{' '}
            {access.denied}.
          </p>
          <button
            className="min-h-11 px-3"
            aria-label={t('Fermer le refus', 'Dismiss denial')}
            onClick={access.clear}
          >
            ×
          </button>
        </div>
      )}
    </section>
  )
}
