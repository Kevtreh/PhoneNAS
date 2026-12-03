import { useCallback, useEffect, useState } from 'react'

type Profile = {
  name: string
  interval_s: number
  workers?: number
  service_states?: Record<string, string>
  version?: number
  pause_heavy: boolean
  thermal_limit_c: number
  is_active: boolean
}
type Task = {
  id: number
  name: string
  action: string
  cron: string
  enabled: boolean
  next_run: string
}
type Run = { id: number; task_id: number; started_at: string; status: string }
type Preview = {
  token: string
  files: { name: string; bytes: number }[]
  bytes: number
  expires_in_s: number
}

export default function MaintenancePanel({ token }: { token: string }) {
  const [role, setRole] = useState('')
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [roots, setRoots] = useState<string[]>([])
  const [root, setRoot] = useState('')
  const [rootTypes, setRootTypes] = useState<Record<string, string>>({})
  const [age, setAge] = useState(24)
  const [recursive, setRecursive] = useState(false)
  const [enabled, setEnabled] = useState(false)
  const [heavy, setHeavy] = useState(false)
  const [preview, setPreview] = useState<Preview | null>(null)
  const [tasks, setTasks] = useState<Task[]>([])
  const [runs, setRuns] = useState<Run[]>([])
  const [jobsEnabled, setJobsEnabled] = useState(false)
  const [managedServices, setManagedServices] = useState<string[]>([])
  const [servicePlan, setServicePlan] = useState<{
    profile: string
    version: number
    enabled: boolean
    items: { name: string; current: string | null; desired: string }[]
  } | null>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const api = useCallback(
    async (path: string, init: RequestInit = {}) => {
      const response = await fetch(`/api/v1${path}`, {
        ...init,
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      })
      if (!response.ok)
        throw new Error(
          `Opération refusée ou indisponible (${response.status}). Aucun résultat à supposer.`,
        )
      return (await response.json()) as unknown
    },
    [token],
  )
  const load = useCallback(
    async (signal?: AbortSignal) => {
      const [power, cleanup, schedules, history, status, catalog] = await Promise.all([
        api('/maintenance/power', { signal }),
        api('/maintenance/cleanup/roots', { signal }),
        api('/maintenance/tasks', { signal }),
        api('/maintenance/tasks/runs/history', { signal }),
        api('/maintenance/tasks/status', { signal }),
        api('/maintenance/power/catalog', { signal }),
      ])
      setProfiles(power as Profile[])
      setManagedServices((catalog as { items?: string[] }).items ?? [])
      const data = cleanup as {
        items: string[]
        enabled: boolean
        heavy_allowed: boolean
        types?: Record<string, string>
      }
      setRoots(data.items)
      setRootTypes(data.types ?? {})
      setRoot((current) => (data.items.includes(current) ? current : (data.items[0] ?? '')))
      setEnabled(data.enabled)
      setHeavy(data.heavy_allowed)
      setTasks(schedules as Task[])
      setRuns(history as Run[])
      setJobsEnabled((status as { enabled: boolean }).enabled)
    },
    [api],
  )
  useEffect(() => {
    const controller = new AbortController()
    void api('/auth/me', { signal: controller.signal })
      .then(async (identity) => {
        const current = (identity as { role: string }).role
        setRole(current)
        if (current === 'admin' || current === 'operator') await load(controller.signal)
      })
      .catch(() => {
        if (!controller.signal.aborted) setMessage('Maintenance inaccessible')
      })
    return () => controller.abort()
  }, [api, load])
  async function mutate(path: string, body: unknown, method = 'POST') {
    setBusy(true)
    setServicePlan(null)
    setMessage('')
    try {
      const outcome = (await api(path, { method, body: JSON.stringify(body) })) as {
        status?: string
      }
      await load()
      setMessage(
        outcome.status && outcome.status !== 'ok'
          ? `Exécution ${outcome.status} : consulter l’historique, aucun succès à supposer.`
          : 'Modification enregistrée et auditée.',
      )
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Résultat non confirmé')
    } finally {
      setBusy(false)
    }
  }
  async function previewServices(name: string) {
    setBusy(true)
    setServicePlan(null)
    try {
      const plan = await api(`/maintenance/power/${name}/services`)
      setServicePlan({
        ...(plan as Omit<NonNullable<typeof servicePlan>, 'profile'>),
        profile: name,
      })
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Aperçu services indisponible')
    } finally {
      setBusy(false)
    }
  }
  async function makePreview() {
    setBusy(true)
    setPreview(null)
    try {
      setPreview(
        (await api('/maintenance/cleanup/preview', {
          method: 'POST',
          body: JSON.stringify({ root, min_age_hours: age, recursive }),
        })) as Preview,
      )
      setMessage('Aperçu uniquement : aucun fichier supprimé. Confirmation valable deux minutes.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Aperçu impossible')
    } finally {
      setBusy(false)
    }
  }
  async function execute() {
    if (
      !preview ||
      !window.confirm(
        `Supprimer définitivement les ${preview.files.length} fichiers de cet aperçu ? Aucune restauration possible.`,
      )
    )
      return
    setBusy(true)
    try {
      const result = (await api('/maintenance/cleanup/execute', {
        method: 'POST',
        body: JSON.stringify({ token: preview.token, confirm: true }),
      })) as { status: string; deleted: number; bytes: number }
      setMessage(
        `Nettoyage ${result.status} : ${result.deleted} fichier(s), ${result.bytes} octets. Vérifier tout résultat partiel.`,
      )
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Résultat non confirmé : refaire un aperçu',
      )
    } finally {
      setBusy(false)
      setPreview(null)
    }
  }
  if (role !== 'admin' && role !== 'operator') return null
  return (
    <section className="space-y-6 rounded-xl border border-neutral-800 p-5">
      <h2 className="text-xl font-semibold">Maintenance PhoneNAS</h2>
      <p className="text-sm text-neutral-400">
        Réglages internes à l’application. Aucun réglage CPU Android ou réseau. Les actions lourdes
        peuvent être suspendues.
      </p>
      {message && (
        <p role="status" className="text-amber-200">
          {message}
        </p>
      )}
      <fieldset disabled={busy} className="space-y-4">
        <legend className="font-semibold">Profils d’énergie</legend>
        {profiles.map((profile) => (
          <form
            key={`${profile.name}-${profile.version}-${profile.interval_s}-${profile.pause_heavy}-${profile.thermal_limit_c}`}
            className="flex flex-wrap items-end gap-3 border-b border-neutral-800 py-3"
            onSubmit={(event) => {
              event.preventDefault()
              const form = new FormData(event.currentTarget)
              void mutate(
                `/maintenance/power/${profile.name}`,
                {
                  interval_s: Number(form.get('interval')),
                  workers: Number(form.get('workers')),
                  service_states: Object.fromEntries(
                    managedServices
                      .map((name) => [name, form.get(`service:${name}`)])
                      .filter(([, value]) => value === 'up' || value === 'down'),
                  ),
                  pause_heavy: form.get('pause') === 'on',
                  thermal_limit_c: Number(form.get('thermal')),
                },
                'PUT',
              )
            }}
          >
            <strong>
              {profile.name}
              {profile.is_active ? ' — actif' : ''}
            </strong>
            <label>
              Intervalle {profile.name} (s)
              <input
                className="ml-2 w-20 rounded bg-neutral-800 p-2"
                name="interval"
                type="number"
                min={5}
                max={60}
                defaultValue={profile.interval_s}
                required
              />
            </label>
            <label>
              Workers collecte {profile.name}
              <input
                name="workers"
                type="number"
                min={1}
                max={8}
                required
                defaultValue={profile.workers ?? 4}
              />
            </label>
            {managedServices.map((name) => (
              <label key={name}>
                Service {name} ({profile.name})
                <select
                  name={`service:${name}`}
                  defaultValue={profile.service_states?.[name] ?? ''}
                >
                  <option value="">Ne pas gérer</option>
                  <option value="up">Actif</option>
                  <option value="down">Arrêté</option>
                </select>
              </label>
            ))}
            <label>
              Seuil thermique {profile.name} (°C)
              <input
                className="ml-2 w-20 rounded bg-neutral-800 p-2"
                name="thermal"
                type="number"
                min={40}
                max={90}
                defaultValue={profile.thermal_limit_c}
                required
              />
            </label>
            <label>
              <input name="pause" type="checkbox" defaultChecked={profile.pause_heavy} /> Suspendre
              les tâches lourdes
            </label>
            <button>Enregistrer {profile.name}</button>
            <button
              type="button"
              disabled={profile.is_active}
              onClick={() => {
                void mutate(`/maintenance/power/${profile.name}/activate`, {})
              }}
            >
              Activer {profile.name}
            </button>
            <button
              type="button"
              disabled={!profile.is_active}
              onClick={() => void previewServices(profile.name)}
            >
              Aperçu services {profile.name}
            </button>
          </form>
        ))}
        <p>
          Les workers limitent les providers concurrents, pas les processus API. Activer un profil
          ne modifie aucun service : appliquer séparément chaque changement après aperçu.
        </p>
        {servicePlan && (
          <div>
            <h3>Services du profil {servicePlan.profile}</h3>
            {!servicePlan.enabled && <p>Actions services désactivées sur le serveur.</p>}
            <ul>
              {servicePlan.items.map((item) => (
                <li key={item.name}>
                  {item.name} : {item.current ?? 'inconnu'} → {item.desired}
                  <button
                    type="button"
                    disabled={
                      !servicePlan.enabled || !item.current || item.current === item.desired
                    }
                    onClick={() => {
                      if (
                        window.confirm(
                          `Appliquer ${item.desired} au service ${item.name} ? Retour arrière manuel via le panneau Services.`,
                        )
                      )
                        void mutate(
                          `/maintenance/power/${servicePlan.profile}/services/${item.name}`,
                          {
                            version: servicePlan.version,
                            expected_state: item.current,
                            confirm: true,
                          },
                        )
                    }}
                  >
                    Appliquer {item.name}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </fieldset>
      <fieldset disabled={busy} className="space-y-3">
        <legend className="font-semibold">Nettoyage avec aperçu</legend>
        <p className="text-sm text-neutral-400">
          Racines dédiées configurées côté serveur ; aucune par défaut. Type sélectif :
          .tmp/.cache/.log ; cache/temp : tous fichiers réguliers anciens ; logs : .log et rotations
          numériques/gzip. Hors liens et montages ; aucun dossier supprimé.
        </p>
        {!roots.length ? (
          <p>Aucune racine de nettoyage autorisée.</p>
        ) : (
          <div className="flex flex-wrap gap-4">
            <label>
              Racine dédiée
              <select
                className="ml-2 rounded bg-neutral-800 p-2"
                value={root}
                onChange={(e) => {
                  setRoot(e.target.value)
                  setPreview(null)
                }}
              >
                {roots.map((name) => (
                  <option key={name}>{name}</option>
                ))}
              </select>
            </label>
            <label>
              Âge minimum (heures)
              <input
                className="ml-2 w-24 rounded bg-neutral-800 p-2"
                type="number"
                min={1}
                max={8760}
                value={age}
                onChange={(e) => {
                  setAge(Number(e.target.value))
                  setPreview(null)
                }}
              />
            </label>
            <label>
              <input
                type="checkbox"
                checked={recursive}
                onChange={(e) => {
                  setRecursive(e.target.checked)
                  setPreview(null)
                }}
              />
              Inclure les sous-dossiers (8 niveaux maximum)
            </label>
            <button
              onClick={() => {
                void makePreview()
              }}
            >
              Prévisualiser sans supprimer
            </button>
          </div>
        )}
        {root && <p>Type de sélection de cette racine : {rootTypes[root] ?? 'selective'}.</p>}
        {!enabled && <p>Suppression désactivée sur le serveur.</p>}
        {!heavy && <p>Tâches lourdes suspendues.</p>}
        {preview && (
          <div>
            <p>
              {preview.files.length} fichier(s), {preview.bytes} octets. Suppression définitive,
              sans restauration.
            </p>
            <ul className="max-h-40 overflow-auto">
              {preview.files.map((file) => (
                <li key={file.name}>
                  {file.name} — {file.bytes} octets
                </li>
              ))}
            </ul>
            <button
              className="mt-3 rounded border border-red-400 p-2 text-red-200 disabled:opacity-40"
              disabled={!enabled || !heavy || !preview.files.length}
              onClick={() => {
                void execute()
              }}
            >
              Confirmer la suppression de cet aperçu
            </button>
          </div>
        )}
      </fieldset>
      <fieldset disabled={busy} className="space-y-3">
        <legend className="font-semibold">Planificateur — horaires UTC</legend>
        <p>
          {jobsEnabled
            ? 'Exécution autorisée sur cette instance.'
            : 'Exécution désactivée sur le serveur ; définitions seules.'}
        </p>
        <ul>
          {tasks.map((task) => (
            <li key={task.id} className="flex flex-wrap gap-4 border-b border-neutral-800 py-2">
              <span>
                {task.name} · {task.action} · {task.cron} UTC ·{' '}
                {task.enabled ? 'activée' : 'désactivée'} · prochaine : {task.next_run}
              </span>
              {role === 'admin' && (
                <button
                  onClick={() => {
                    if (window.confirm('Confirmer le changement de planification ?'))
                      void mutate(
                        `/maintenance/tasks/${task.id}`,
                        {
                          name: task.name,
                          action: task.action,
                          cron: task.cron,
                          enabled: !task.enabled,
                        },
                        'PUT',
                      )
                  }}
                >
                  {task.enabled ? 'Désactiver' : 'Activer'} {task.name}
                </button>
              )}
              <button
                disabled={!jobsEnabled || !task.enabled}
                onClick={() => {
                  if (window.confirm(`Exécuter maintenant ${task.name} ?`))
                    void mutate(`/maintenance/tasks/${task.id}/run`, undefined)
                }}
              >
                Exécuter {task.name}
              </button>
            </li>
          ))}
        </ul>
        {role === 'admin' && (
          <form
            className="flex flex-wrap gap-3"
            onSubmit={(event) => {
              event.preventDefault()
              const form = new FormData(event.currentTarget)
              void mutate('/maintenance/tasks', {
                name: form.get('name'),
                action: form.get('action'),
                cron: form.get('cron'),
                enabled: false,
              })
            }}
          >
            <label>
              Nom de tâche
              <input
                className="ml-2 rounded bg-neutral-800 p-2"
                name="name"
                required
                maxLength={64}
                pattern="[a-zA-Z0-9_. -]+"
              />
            </label>
            <label>
              Action planifiée
              <select className="ml-2 rounded bg-neutral-800 p-2" name="action">
                <option value="metrics.purge">Purge métriques selon rétention</option>
                <option value="database.optimize">Optimiser SQLite</option>
                <option value="logs.rotate">Rotation et rétention des logs PhoneNAS</option>
                <option value="power.performance">Profil performance</option>
                <option value="power.balanced">Profil équilibré</option>
                <option value="power.eco">Profil éco</option>
              </select>
            </label>
            <label>
              Cron UTC
              <input
                className="ml-2 rounded bg-neutral-800 p-2"
                name="cron"
                required
                defaultValue="0 * * * *"
                maxLength={100}
              />
            </label>
            <button>Créer désactivée</button>
          </form>
        )}
        <h3 className="font-semibold">100 dernières exécutions</h3>
        <ul className="max-h-40 overflow-auto text-sm">
          {runs.map((run) => (
            <li key={run.id}>
              {run.started_at} · tâche {run.task_id} · {run.status}
            </li>
          ))}
        </ul>
      </fieldset>
    </section>
  )
}
