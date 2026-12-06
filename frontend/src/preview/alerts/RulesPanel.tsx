import { useAccess } from '../access/context'
import { useProtectedState } from '../access/useProtectedState'
import PermissionButton from '../access/PermissionButton'
import { useRef, useState } from 'react'
import { stepRule, initialRuntime, type Runtime, type Outcome } from './engine'
import Overlay from '../components/Overlay'
import {
  evaluateRule,
  limit,
  metrics,
  operators,
  severities,
  validRule,
  type Metric,
  type Operator,
  type Rule,
  type Severity,
} from './rules'
const button =
  'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm hover:border-teal-400 disabled:opacity-40'
const input =
  'mt-2 min-h-11 w-full min-w-0 rounded-lg border border-slate-700 bg-slate-950 p-2 text-base sm:text-sm'
export default function RulesPanel({
  english,
  onScenario,
  onDisable,
  sessionValues,
}: {
  english: boolean
  sessionValues?: Record<Metric, number>
  onScenario: (rule: Rule, value: number, elapsed: number, outcome?: string) => void
  onDisable: (id: number) => void
}) {
  const t = (fr: string, en: string) => (english ? en : fr)
  const access = useAccess()
  const [rules, setRules] = useProtectedState<Rule[]>('alerts.configure', [
    {
      id: 1,
      metric: 'battery-temperature',
      operator: 'ge',
      threshold: 40,
      duration: 60,
      severity: 'warning',
      enabled: true,
    },
  ])
  const [creating, setCreating] = useState(false)
  const [editing, setEditing] = useState<number | null>(null)
  const [deleting, setDeleting] = useState<number | null>(null)
  const [advanced, setAdvanced] = useState({
    cooldown: '0',
    hysteresis: '0',
    silenceStart: '0',
    silenceEnd: '0',
    action: 'record' as 'record' | 'backup',
  })
  const runtime = useRef<Record<number, Runtime>>({})
  const [clock, setClock] = useState('0')
  const [metric, setMetric] = useState<Metric>('cpu')
  const [operator, setOperator] = useState<Operator>('ge')
  const [threshold, setThreshold] = useState('85')
  const [duration, setDuration] = useState('60')
  const [severity, setSeverity] = useState<Severity>('warning')
  const [testing, setTesting] = useState<Rule | null>(null)
  const [value, setValue] = useState('90')
  const [elapsed, setElapsed] = useState('60')
  const [result, setResult] = useState<Outcome | ''>('')
  const nextId = useRef(2)
  const label = (key: Metric) =>
    key === 'cpu'
      ? t('CPU (%)', 'CPU (%)')
      : key === 'storage'
        ? t('Stockage utilisé (%)', 'Used storage (%)')
        : t('Température batterie (°C)', 'Battery temperature (°C)')
  const level = (key: Severity) =>
    key === 'info'
      ? t('Information', 'Info')
      : key === 'warning'
        ? t('Avertissement', 'Warning')
        : t('Critique', 'Critical')
  const draft = {
    metric,
    operator,
    threshold: Number(threshold),
    duration: Number(duration),
    severity,
    cooldown: Number(advanced.cooldown),
    hysteresis: Number(advanced.hysteresis),
    silenceStart: Number(advanced.silenceStart),
    silenceEnd: Number(advanced.silenceEnd),
    action: advanced.action,
  }
  const valid =
    Object.values(advanced).every((v) => v.trim() !== '') &&
    threshold.trim() !== '' &&
    duration.trim() !== '' &&
    validRule(draft) &&
    !rules.some(
      (row) =>
        row.id !== editing &&
        row.metric === metric &&
        row.operator === operator &&
        row.threshold === draft.threshold &&
        row.duration === draft.duration,
    ) &&
    (editing !== null || rules.length < 10)
  const testValid =
    !!testing &&
    value.trim() !== '' &&
    elapsed.trim() !== '' &&
    evaluateRule(testing, Number(value), Number(elapsed)) !== 'invalid'
  return (
    <section
      className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4 sm:p-5"
      aria-label={t('Règles fictives', 'Synthetic rules')}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2>{t('Règles à seuil simulées', 'Simulated threshold rules')}</h2>
        <PermissionButton
          action="alerts.configure"
          className={button}
          disabled={rules.length >= 10}
          onClick={() => {
            setEditing(null)
            setAdvanced({
              cooldown: '0',
              hysteresis: '0',
              silenceStart: '0',
              silenceEnd: '0',
              action: 'record',
            })
            setCreating(true)
          }}
        >
          {t('Ajouter une règle', 'Add rule')}
        </PermissionButton>
      </div>
      <p className="my-4 text-xs text-amber-200">
        {t(
          '10 règles maximum. Horloge T0 et durée soutenue déclarées, aucun capteur ni envoi. Cooldown, hystérésis et silence simulés ; un épisode ouvert par règle. Action fermée : journal ou sauvegarde mock, soumise au rôle et à la maintenance.',
          'Maximum 10 rules. Declared T0 clock and sustained duration, no sensor or delivery. Simulated cooldown, hysteresis and silence; one open episode per rule. Closed action: record or mock backup, subject to role and maintenance.',
        )}
      </p>
      <div className="space-y-3">
        {rules.map((rule) => (
          <article
            key={rule.id}
            className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 p-4"
          >
            <div className="text-sm">
              <h3>
                {t('Règle', 'Rule')} #{rule.id} · {label(rule.metric)}
              </h3>
              <p className="mt-2 text-xs text-slate-400">
                {rule.operator === 'ge' ? '≥' : '≤'} {rule.threshold} · {rule.duration} s ·{' '}
                {level(rule.severity)} ·{' '}
                {rule.enabled ? t('Active', 'Active') : t('En pause', 'Paused')}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <PermissionButton
                action="alerts.configure"
                className={button}
                aria-label={`${t('Modifier la règle', 'Edit rule')} ${rule.id}`}
                onClick={() => {
                  setEditing(rule.id)
                  setMetric(rule.metric)
                  setOperator(rule.operator)
                  setThreshold(String(rule.threshold))
                  setDuration(String(rule.duration))
                  setSeverity(rule.severity)
                  setAdvanced({
                    cooldown: String(rule.cooldown ?? 0),
                    hysteresis: String(rule.hysteresis ?? 0),
                    silenceStart: String(rule.silenceStart ?? 0),
                    silenceEnd: String(rule.silenceEnd ?? 0),
                    action: rule.action ?? 'record',
                  })
                  setCreating(true)
                }}
              >
                {t('Modifier', 'Edit')}
              </PermissionButton>
              <PermissionButton
                action="alerts.configure"
                className={button}
                aria-label={`${t('Supprimer la règle', 'Delete rule')} ${rule.id}`}
                onClick={() => setDeleting(rule.id)}
              >
                {t('Supprimer', 'Delete')}
              </PermissionButton>
              <PermissionButton
                action="alerts.configure"
                className={button}
                aria-label={`${t('Basculer la règle', 'Toggle rule')} ${rule.id}`}
                aria-pressed={rule.enabled}
                onClick={() => {
                  setRules((rows) =>
                    rows.map((row) =>
                      row.id === rule.id ? { ...row, enabled: !row.enabled } : row,
                    ),
                  )
                  if (rule.enabled) {
                    onDisable(rule.id)
                    runtime.current[rule.id] = {
                      ...(runtime.current[rule.id] ?? initialRuntime),
                      active: false,
                    }
                  }
                }}
              >
                {rule.enabled ? t('Mettre en pause', 'Pause') : t('Activer', 'Enable')}
              </PermissionButton>
              <PermissionButton
                action="alerts.respond"
                className={button}
                disabled={!rule.enabled}
                aria-label={`${t('Tester la règle', 'Test rule')} ${rule.id}`}
                onClick={() => {
                  setValue(String(Math.min(rule.threshold + 5, limit(rule.metric))))
                  setElapsed(String(rule.duration))
                  setResult('')
                  setTesting(rule)
                }}
              >
                {t('Tester le scénario', 'Test scenario')}
              </PermissionButton>
            </div>
          </article>
        ))}
      </div>
      {creating && (
        <Overlay
          title={
            editing === null
              ? t('Nouvelle règle fictive', 'New synthetic rule')
              : t('Modifier la règle fictive', 'Edit synthetic rule')
          }
          titleId="rule-create-title"
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          onClose={() => setCreating(false)}
        >
          <form
            className="space-y-4"
            onSubmit={(event) => {
              event.preventDefault()
              if (!access.require('alerts.configure')) return
              if (!valid) return
              const id = editing ?? nextId.current++
              if (editing !== null) {
                onDisable(id)
                delete runtime.current[id]
              }
              setRules((rows) =>
                editing === null
                  ? [...rows, { ...draft, id, enabled: true }]
                  : rows.map((row) =>
                      row.id === id ? { ...draft, id, enabled: row.enabled } : row,
                    ),
              )
              setCreating(false)
            }}
          >
            <label className="block text-sm">
              {t('Métrique', 'Metric')}
              <select
                className={input}
                value={metric}
                onChange={(event) => setMetric(event.target.value as Metric)}
              >
                {metrics.map((key) => (
                  <option key={key} value={key}>
                    {label(key)}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm">
              {t('Opérateur', 'Operator')}
              <select
                className={input}
                value={operator}
                onChange={(event) => setOperator(event.target.value as Operator)}
              >
                {operators.map((key) => (
                  <option key={key} value={key}>
                    {key === 'ge' ? '≥' : '≤'}
                  </option>
                ))}
              </select>
            </label>
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-sm">
                {t('Seuil', 'Threshold')}
                <input
                  required
                  type="number"
                  min={0}
                  max={limit(metric)}
                  step="any"
                  className={input}
                  value={threshold}
                  onChange={(event) => setThreshold(event.target.value)}
                />
              </label>
              <label className="block text-sm">
                {t('Durée soutenue (secondes)', 'Sustained duration (seconds)')}
                <input
                  required
                  type="number"
                  min={0}
                  max={3600}
                  step={1}
                  className={input}
                  value={duration}
                  onChange={(event) => setDuration(event.target.value)}
                />
              </label>
            </div>
            <label className="block text-sm">
              {t('Sévérité', 'Severity')}
              <select
                className={input}
                value={severity}
                onChange={(event) => setSeverity(event.target.value as Severity)}
              >
                {severities.map((key) => (
                  <option key={key} value={key}>
                    {level(key)}
                  </option>
                ))}
              </select>
            </label>
            <fieldset className="grid gap-3 sm:grid-cols-2">
              <legend>{t('Politique fictive avancée', 'Advanced synthetic policy')}</legend>
              {(['cooldown', 'hysteresis', 'silenceStart', 'silenceEnd'] as const).map((key) => (
                <label key={key} className="text-sm">
                  {key === 'cooldown'
                    ? t('Cooldown (secondes)', 'Cooldown (seconds)')
                    : key === 'hysteresis'
                      ? t('Marge d’hystérésis', 'Hysteresis margin')
                      : key === 'silenceStart'
                        ? t('Silence début T0 (s)', 'Silence start T0 (s)')
                        : t('Silence fin T0 (s)', 'Silence end T0 (s)')}
                  <input
                    className={input}
                    required
                    type="number"
                    min={0}
                    step={key === 'hysteresis' ? 'any' : 1}
                    value={advanced[key]}
                    onChange={(e) => setAdvanced((v) => ({ ...v, [key]: e.target.value }))}
                  />
                </label>
              ))}
              <label>
                {t('Action autorisée', 'Allowed action')}
                <select
                  className={input}
                  value={advanced.action}
                  onChange={(e) =>
                    setAdvanced((v) => ({ ...v, action: e.target.value as 'record' | 'backup' }))
                  }
                >
                  <option value="record">{t('Journal uniquement', 'Record only')}</option>
                  <option value="backup">{t('Sauvegarde mock', 'Mock backup')}</option>
                </select>
              </label>
              <p className="text-xs text-slate-400">
                {t(
                  'Cooldown 0–86400 s ; marge ≤ distance au bord de la métrique ; silence [début, fin[ dans 0–604800 s. 0/0 désactive le silence. Modifier résout l’ancien épisode et réinitialise son scénario.',
                  'Cooldown 0–86400 s; margin within metric bounds; silence [start, end) within 0–604800 s. 0/0 disables silence. Editing resolves the old episode and resets its scenario.',
                )}
              </p>
            </fieldset>
            {!valid && (
              <p className="text-xs text-amber-200">
                {t(
                  'Valeurs requises dans les bornes affichées, durée entière, sans doublon métrique/opérateur/seuil/durée.',
                  'Values required within displayed bounds, whole-second duration, no duplicate metric/operator/threshold/duration.',
                )}
              </p>
            )}
            <div className="flex flex-wrap justify-end gap-2">
              <button type="button" className={button} onClick={() => setCreating(false)}>
                {t('Annuler', 'Cancel')}
              </button>
              <PermissionButton action="alerts.configure" className={button} disabled={!valid}>
                {editing === null
                  ? t('Créer la règle fictive', 'Create synthetic rule')
                  : t('Enregistrer la règle fictive', 'Save synthetic rule')}
              </PermissionButton>
            </div>
          </form>
        </Overlay>
      )}
      {deleting !== null && (
        <Overlay
          title={t('Supprimer la règle fictive ?', 'Delete synthetic rule?')}
          titleId="rule-delete-title"
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          onClose={() => setDeleting(null)}
        >
          <p>
            {t(
              'L’épisode associé sera résolu, son historique conservé.',
              'The associated episode will be resolved, its history retained.',
            )}
          </p>
          <button className={button} onClick={() => setDeleting(null)}>
            {t('Annuler', 'Cancel')}
          </button>
          <PermissionButton
            action="alerts.configure"
            className={button}
            onClick={() => {
              if (!access.require('alerts.configure')) return
              onDisable(deleting)
              setRules((rows) => rows.filter((r) => r.id !== deleting))
              delete runtime.current[deleting]
              setDeleting(null)
            }}
          >
            {t('Confirmer la suppression de règle', 'Confirm rule deletion')}
          </PermissionButton>
        </Overlay>
      )}
      {!rules.length && (
        <p>
          {t(
            'Aucune règle fictive. Ajoutez une règle pour commencer.',
            'No synthetic rules. Add a rule to begin.',
          )}
        </p>
      )}
      {testing && (
        <Overlay
          title={`${t('Tester la règle', 'Test rule')} ${testing.id}`}
          titleId="rule-test-title"
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          onClose={() => setTesting(null)}
        >
          <p className="mb-4 text-xs text-slate-400">
            {label(testing.metric)} ·{' '}
            {t(
              'La durée est une donnée de scénario, pas un temps attendu réellement. Une condition redevenue normale résout l’épisode associé. T0 ne recule pas ; la politique s’applique à l’instant déclaré, pas rétroactivement.',
              'Duration is scenario data, not actual elapsed waiting time. A cleared condition resolves its associated episode. T0 must not go backwards; policy applies at the declared instant, not retroactively.',
            )}
          </p>
          <form
            className="space-y-4"
            onSubmit={(event) => {
              event.preventDefault()
              if (!access.require('alerts.respond') || !testValid) return
              const current = rules.find((r) => r.id === testing.id)
              if (!current) return
              const step = stepRule(
                current,
                runtime.current[current.id] ?? initialRuntime,
                Number(value),
                Number(elapsed),
                Number(clock),
              )
              runtime.current[current.id] = step.runtime
              onScenario(current, Number(value), Number(elapsed), step.outcome)
              setResult(step.outcome)
            }}
          >
            {sessionValues && (
              <button
                type="button"
                className={button}
                onClick={() => setValue(String(sessionValues[testing.metric]))}
              >
                {t('Utiliser la valeur de synthèse', 'Use overview value')}
              </button>
            )}
            <label className="block text-sm">
              {t('Horloge fictive T0 (secondes)', 'Synthetic T0 clock (seconds)')}
              <input
                className={input}
                type="number"
                required
                min={0}
                max={604800}
                step={1}
                value={clock}
                onChange={(e) => setClock(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              {t('Valeur de test', 'Test value')}
              <input
                required
                type="number"
                min={0}
                max={limit(testing.metric)}
                step="any"
                className={input}
                value={value}
                onChange={(event) => setValue(event.target.value)}
              />
            </label>
            <label className="block text-sm">
              {t('Durée de test (secondes)', 'Test duration (seconds)')}
              <input
                required
                type="number"
                min={0}
                max={3600}
                step={1}
                className={input}
                value={elapsed}
                onChange={(event) => setElapsed(event.target.value)}
              />
            </label>
            <p role="status" className="text-sm text-teal-300">
              {result &&
                {
                  trigger: t('Épisode ouvert', 'Episode opened'),
                  clear: t(
                    'Condition normale : épisode résolu',
                    'Normal condition: episode resolved',
                  ),
                  hold: t(
                    'Épisode maintenu par hystérésis / dédoublonnage',
                    'Episode held by hysteresis / deduplication',
                  ),
                  pending: t('Durée insuffisante', 'Insufficient duration'),
                  paused: t('Règle en pause', 'Rule paused'),
                  invalid: t(
                    'Scénario invalide : horloge entière croissante 0–604800, valeurs dans les bornes.',
                    'Invalid scenario: increasing integer clock 0–604800, values within bounds.',
                  ),
                  silenced: t(
                    'Plage de silence : aucun épisode ni action',
                    'Silence window: no episode or action',
                  ),
                  cooldown: t(
                    'Cooldown : aucun nouvel épisode ni action',
                    'Cooldown: no new episode or action',
                  ),
                }[result]}
            </p>
            <PermissionButton action="alerts.respond" className={button} disabled={!testValid}>
              {t('Évaluer sans envoi', 'Evaluate without sending')}
            </PermissionButton>
          </form>
        </Overlay>
      )}
    </section>
  )
}
