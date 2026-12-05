import { useAccess } from '../access/context'
import { useProtectedState } from '../access/useProtectedState'
import PermissionButton from '../access/PermissionButton'
import { useRef, useState } from 'react'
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
}: {
  english: boolean
  onScenario: (rule: Rule, value: number, elapsed: number) => void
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
  const [metric, setMetric] = useState<Metric>('cpu')
  const [operator, setOperator] = useState<Operator>('ge')
  const [threshold, setThreshold] = useState('85')
  const [duration, setDuration] = useState('60')
  const [severity, setSeverity] = useState<Severity>('warning')
  const [testing, setTesting] = useState<Rule | null>(null)
  const [value, setValue] = useState('90')
  const [elapsed, setElapsed] = useState('60')
  const [result, setResult] = useState('')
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
  }
  const valid =
    threshold.trim() !== '' &&
    duration.trim() !== '' &&
    validRule(draft) &&
    !rules.some(
      (row) =>
        row.metric === metric &&
        row.operator === operator &&
        row.threshold === draft.threshold &&
        row.duration === draft.duration,
    ) &&
    rules.length < 10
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
          onClick={() => setCreating(true)}
        >
          {t('Ajouter une règle', 'Add rule')}
        </PermissionButton>
      </div>
      <p className="my-4 text-xs text-amber-200">
        {t(
          '10 règles maximum. Tests manuels uniquement : valeur et durée soutenue déclarées, sans capteur, timer ou notification réelle. Une seule alerte non résolue par règle ; pas de temporisation anti-spam ni hystérésis réelle.',
          'Maximum 10 rules. Manual tests only: declared value and sustained duration, no sensor, timer or actual notification. One unresolved alert per rule; no actual cooldown or hysteresis.',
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
                aria-label={`${t('Basculer la règle', 'Toggle rule')} ${rule.id}`}
                aria-pressed={rule.enabled}
                onClick={() => {
                  setRules((rows) =>
                    rows.map((row) =>
                      row.id === rule.id ? { ...row, enabled: !row.enabled } : row,
                    ),
                  )
                  if (rule.enabled) onDisable(rule.id)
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
          title={t('Nouvelle règle fictive', 'New synthetic rule')}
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
              const id = nextId.current++
              setRules((rows) => [...rows, { ...draft, id, enabled: true }])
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
                {t('Créer la règle fictive', 'Create synthetic rule')}
              </PermissionButton>
            </div>
          </form>
        </Overlay>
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
              'La durée est une donnée de scénario, pas un temps attendu réellement. Une condition redevenue normale résout l’épisode associé.',
              'Duration is scenario data, not actual elapsed waiting time. A cleared condition resolves its associated episode.',
            )}
          </p>
          <form
            className="space-y-4"
            onSubmit={(event) => {
              event.preventDefault()
              if (!access.require('alerts.respond') || !testValid) return
              const evaluation = evaluateRule(testing, Number(value), Number(elapsed))
              onScenario(testing, Number(value), Number(elapsed))
              setResult(
                evaluation === 'trigger'
                  ? t(
                      'Seuil et durée atteints : épisode ouvert ou déjà présent.',
                      'Threshold and duration reached: episode opened or already present.',
                    )
                  : evaluation === 'clear'
                    ? t(
                        'Condition normale : épisode associé résolu si présent.',
                        'Normal condition: associated episode resolved if present.',
                      )
                    : t(
                        'Durée insuffisante : aucune nouvelle alerte.',
                        'Insufficient duration: no new alert.',
                      ),
              )
            }}
          >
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
              {result}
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
