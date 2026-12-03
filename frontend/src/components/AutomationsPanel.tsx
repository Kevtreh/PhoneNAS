import { useCallback, useEffect, useState } from 'react'

type Body = {
  kind: string
  target: string
  enabled: boolean
  cooldown_s: number
  min_age_hours: number
}
type Policy = Body & { rule_id: number; version: number }
type Run = {
  id: number
  rule_id: number
  kind: string
  target: string
  status: string
  result_code: string | null
}
type State = { enabled: boolean; services: string[]; roots: string[]; items: Policy[] }
type Plan = {
  runId: number
  token: string
  files: { name: string; bytes: number }[]
  bytes: number
}
const empty: Body = {
  kind: 'power.eco',
  target: '',
  enabled: false,
  cooldown_s: 900,
  min_age_hours: 24,
}

export default function AutomationsPanel({ token }: { token: string }) {
  const [role, setRole] = useState<string | null>(null)
  const [data, setData] = useState<State | null>(null)
  const [rules, setRules] = useState<{ id: number; name: string }[]>([])
  const [runs, setRuns] = useState<Run[]>([])
  const [draft, setDraft] = useState<Body>(empty)
  const [ruleId, setRuleId] = useState('')
  const [plan, setPlan] = useState<Plan | null>(null)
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
          `Automatisation refusée ou indisponible (${response.status}). Aucun effet à supposer.`,
        )
      return (await response.json()) as unknown
    },
    [token],
  )
  const load = useCallback(
    async (signal?: AbortSignal) => {
      const me = (await api('/auth/me', { signal })) as { role: string }
      setRole(me.role)
      if (!['admin', 'operator'].includes(me.role)) return
      const [state, history, alerts] = await Promise.all([
        api('/automations', { signal }),
        api('/automations/runs', { signal }),
        api('/alerts/rules', { signal }),
      ])
      setData(state as State)
      setRuns(history as Run[])
      setRules(alerts as { id: number; name: string }[])
    },
    [api],
  )
  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal).catch(() => {
      if (!controller.signal.aborted) setMessage('Automatisations indisponibles.')
    })
    return () => controller.abort()
  }, [load])
  async function perform(action: () => Promise<unknown>) {
    setBusy(true)
    setPlan(null)
    setMessage('')
    try {
      await action()
      await load()
      setMessage('Opération enregistrée ; consulter le résultat serveur.')
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Issue inconnue ; inspecter avant nouvel essai.',
      )
    } finally {
      setBusy(false)
    }
  }
  async function preview(run: Run) {
    setBusy(true)
    setPlan(null)
    try {
      setPlan({
        ...((await api(`/automations/runs/${run.id}/preview`, { method: 'POST' })) as Omit<
          Plan,
          'runId'
        >),
        runId: run.id,
      })
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Aperçu indisponible.')
    } finally {
      setBusy(false)
    }
  }
  if (role !== null && !['admin', 'operator'].includes(role)) return null
  const targets = draft.kind === 'cleanup' ? data?.roots : data?.services
  return (
    <section
      aria-label="Règles actionnables"
      className="space-y-4 rounded-xl border border-neutral-800 p-5"
    >
      <h2 className="text-xl font-semibold">Règles « si… alors… »</h2>
      <p role="status">{message}</p>
      <p>
        Exécution serveur : {data ? (data.enabled ? 'autorisée' : 'désactivée') : 'indisponible'}.
        Une action par épisode, sans retry automatique. Les notifications se configurent dans les
        règles d’alerte.
      </p>
      <p>
        Maintenance et révocation suspendent les effets. Les profils changent uniquement les
        réglages internes ; les services restent à appliquer séparément. Le nettoyage exige toujours
        un aperçu puis une confirmation humaine.
      </p>
      <button disabled={busy} onClick={() => void perform(() => load())}>
        Actualiser les actions
      </button>
      <ul>
        {data?.items.map((item) => (
          <li key={item.rule_id}>
            Règle #{item.rule_id} → {item.kind} {item.target} — {item.enabled ? 'active' : 'off'}
            {role === 'admin' && (
              <>
                <button
                  disabled={busy}
                  onClick={() => {
                    setRuleId(String(item.rule_id))
                    setDraft({
                      kind: item.kind,
                      target: item.target,
                      enabled: item.enabled,
                      cooldown_s: item.cooldown_s,
                      min_age_hours: item.min_age_hours,
                    })
                    setPlan(null)
                  }}
                >
                  Modifier action #{item.rule_id}
                </button>
                {item.enabled && (
                  <button
                    disabled={busy}
                    onClick={() =>
                      void perform(() =>
                        api(`/automations/${item.rule_id}`, {
                          method: 'PUT',
                          body: JSON.stringify({
                            kind: item.kind,
                            target: item.target,
                            enabled: false,
                            cooldown_s: item.cooldown_s,
                            min_age_hours: item.min_age_hours,
                          }),
                        }),
                      )
                    }
                  >
                    Désactiver action #{item.rule_id}
                  </button>
                )}
              </>
            )}
          </li>
        ))}
      </ul>
      {role === 'admin' && (
        <form
          onSubmit={(event) => {
            event.preventDefault()
            if (
              draft.enabled &&
              !window.confirm(
                'Activer cette action automatique ? Un restart peut interrompre un service ; le nettoyage demandera encore un aperçu et une confirmation.',
              )
            )
              return
            void perform(() =>
              api(`/automations/${ruleId}`, { method: 'PUT', body: JSON.stringify(draft) }),
            )
          }}
        >
          <fieldset disabled={busy} className="space-x-3">
            <legend>Associer une action désactivée par défaut</legend>
            <label>
              Règle source{' '}
              <select
                required
                value={ruleId}
                onChange={(event) => {
                  setRuleId(event.target.value)
                  setDraft(empty)
                }}
              >
                <option value="">Choisir</option>
                {rules.map((rule) => (
                  <option key={rule.id} value={rule.id}>
                    {rule.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Action fermée{' '}
              <select
                value={draft.kind}
                onChange={(event) => setDraft({ ...draft, kind: event.target.value, target: '' })}
              >
                {[
                  'power.performance',
                  'power.balanced',
                  'power.eco',
                  'service.restart',
                  'cleanup',
                ].map((kind) => (
                  <option key={kind}>{kind}</option>
                ))}
              </select>
            </label>
            {!draft.kind.startsWith('power.') && (
              <label>
                Cible autorisée{' '}
                <select
                  required
                  value={draft.target}
                  onChange={(event) => setDraft({ ...draft, target: event.target.value })}
                >
                  <option value="">Choisir</option>
                  {targets?.map((target) => (
                    <option key={target}>{target}</option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Délai entre épisodes (s){' '}
              <input
                required
                type="number"
                min={60}
                max={86400}
                value={draft.cooldown_s}
                onChange={(event) => setDraft({ ...draft, cooldown_s: Number(event.target.value) })}
              />
            </label>
            {draft.kind === 'cleanup' && (
              <label>
                Âge minimum des fichiers (h){' '}
                <input
                  required
                  type="number"
                  min={1}
                  max={8760}
                  value={draft.min_age_hours}
                  onChange={(event) =>
                    setDraft({ ...draft, min_age_hours: Number(event.target.value) })
                  }
                />
              </label>
            )}
            <label>
              <input
                type="checkbox"
                checked={draft.enabled}
                onChange={(event) => setDraft({ ...draft, enabled: event.target.checked })}
              />
              Autoriser cette action
            </label>
            <button>Enregistrer l’action</button>
          </fieldset>
        </form>
      )}
      <ul>
        {runs.map((run) => (
          <li key={run.id}>
            Action #{run.id} — {run.kind} {run.target} — {run.status} —{' '}
            {run.result_code ?? 'en attente'}
            {run.status === 'awaiting_confirmation' && (
              <button disabled={busy || !data?.enabled} onClick={() => void preview(run)}>
                Aperçu nettoyage #{run.id}
              </button>
            )}
          </li>
        ))}
      </ul>
      {plan && (
        <div>
          <p>
            {plan.files.length} fichier(s), {plan.bytes} octets. Suppression définitive, sans
            restauration.
          </p>
          <ul>
            {plan.files.map((file) => (
              <li key={file.name}>
                {file.name} — {file.bytes} octets
              </li>
            ))}
          </ul>
          <button
            disabled={busy || !plan.files.length}
            onClick={() => {
              if (
                window.confirm('Confirmer la suppression définitive des fichiers de cet aperçu ?')
              )
                void perform(() =>
                  api(`/automations/runs/${plan.runId}/confirm`, {
                    method: 'POST',
                    body: JSON.stringify({ token: plan.token, confirm: true }),
                  }),
                )
            }}
          >
            Confirmer ce nettoyage conditionnel
          </button>
        </div>
      )}
    </section>
  )
}
