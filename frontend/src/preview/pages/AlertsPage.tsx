import EmptyState from '../components/EmptyState'
import LoadScenario from '../monitoring/LoadScenario'
import { useAccess } from '../access/context'
import PermissionButton from '../access/PermissionButton'
import { useRef, useState } from 'react'
import RulesPanel from '../alerts/RulesPanel'
import { evaluateRule, severities, type Rule, type Severity } from '../alerts/rules'
import type { DemoState } from '../hooks/useDemoState'
export default function AlertsPage({ model }: { model: DemoState }) {
  const access = useAccess()
  const { section, localize, alerts, setAlerts, t, act, card, button, english } = model
  const nextId = useRef(3)
  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('all')
  const [severity, setSeverity] = useState('all')
  const level = (key: Severity) =>
    key === 'info'
      ? t('Information', 'Info')
      : key === 'warning'
        ? t('Avertissement', 'Warning')
        : t('Critique', 'Critical')
  const filtered = alerts.filter(
    (row) =>
      (severity === 'all' || severity === row.severity) &&
      (status === 'all' ||
        (status === 'resolved'
          ? row.resolved
          : status === 'acknowledged'
            ? row.acknowledged && !row.resolved
            : !row.acknowledged && !row.resolved)) &&
      `${localize(row.title)} ${localize(row.detail)}`
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  )
  function scenario(rule: Rule, value: number, elapsed: number, outcome?: string) {
    if (!access.require('alerts.respond')) return
    const evaluation = outcome ?? evaluateRule(rule, value, elapsed)
    if (evaluation === 'trigger') {
      const id = nextId.current++
      setAlerts((rows) =>
        rows.some((row) => row.ruleId === rule.id && !row.resolved)
          ? rows
          : [
              {
                id,
                ruleId: rule.id,
                title: t('Alerte de règle fictive', 'Synthetic rule alert'),
                detail: `#${rule.id} · ${rule.metric} · ${value} · ${elapsed} s`,
                severity: rule.severity,
                acknowledged: false,
                resolved: false,
              },
              ...rows,
            ].slice(0, 50),
      )
    }
    if (evaluation === 'trigger' && rule.action === 'backup') {
      if (model.maintenance || !access.can('maintenance.execute')) {
        act(
          t(
            'Alerte ouverte ; action sauvegarde refusée (maintenance ou permission). Aucun rattrapage automatique.',
            'Alert opened; backup action refused (maintenance or permission). No automatic catch-up.',
          ),
        )
        return
      }
      model.runHeavy(() => {
        model.setBackups((n) => n + 1)
        act(t('Action de règle : sauvegarde mock créée', 'Rule action: mock backup created'))
      })
      return
    }
    if (evaluation === 'clear')
      setAlerts((rows) =>
        rows.map((row) => (row.ruleId === rule.id ? { ...row, resolved: true } : row)),
      )
    act(
      t(
        'Scénario évalué localement, aucun message envoyé',
        'Scenario evaluated locally, no message sent',
      ),
    )
  }
  return (
    <div hidden={section !== 'Alertes'} className="space-y-5">
      <LoadScenario english={english}>
        <RulesPanel
          english={english}
          sessionValues={{ cpu: model.cpu, 'battery-temperature': 36.4, storage: 66 }}
          onScenario={scenario}
          onDisable={(id) => {
            setAlerts((rows) =>
              rows.map((row) => (row.ruleId === id ? { ...row, resolved: true } : row)),
            )
            act(
              t('Règle en pause, épisode fictif résolu', 'Rule paused, synthetic episode resolved'),
            )
          }}
        />
        <section className={card}>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h2>{t('Centre de notifications', 'Notification center')}</h2>
            <PermissionButton
              action="alerts.respond"
              className={button}
              onClick={() => {
                const id = nextId.current++
                setAlerts((items) => [
                  {
                    id,
                    title: t('Alerte de test', 'Test alert'),
                    detail: t(
                      'Canaux Telegram / e-mail / ntfy / SMS simulés',
                      'Simulated Telegram / email / ntfy / SMS channels',
                    ),
                    acknowledged: false,
                    resolved: false,
                    severity: 'info',
                  },
                  ...items.slice(0, 49),
                ])
                act(
                  t(
                    'Notification simulée, aucun message envoyé',
                    'Notification simulated, no message sent',
                  ),
                )
              }}
            >
              {t('Tester une alerte', 'Test alert')}
            </PermissionButton>
          </div>
          <p className="mb-4 text-xs text-slate-500">
            {t(
              'Historique fictif limité aux 50 dernières alertes.',
              'Synthetic history limited to the last 50 alerts.',
            )}{' '}
            {t(
              'Résoudre clôture l’épisode sans supprimer sa trace. Une règle en pause résout son épisode.',
              'Resolving closes the episode without removing its record. Pausing a rule resolves its episode.',
            )}
          </p>
          <div className="mb-4 grid gap-3 sm:grid-cols-3">
            <input
              type="search"
              className="min-h-11 min-w-0 rounded-lg border border-slate-700 bg-slate-950 p-2"
              aria-label={t('Rechercher les alertes', 'Search alerts')}
              placeholder={t('Rechercher…', 'Search…')}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
            <select
              aria-label={t('État des alertes', 'Alert status')}
              className="min-h-11 rounded-lg border border-slate-700 bg-slate-950 p-2"
              value={status}
              onChange={(event) => setStatus(event.target.value)}
            >
              <option value="all">{t('Tous les états', 'All statuses')}</option>
              <option value="open">{t('Ouvertes', 'Open')}</option>
              <option value="acknowledged">{t('Acquittées', 'Acknowledged')}</option>
              <option value="resolved">{t('Résolues', 'Resolved')}</option>
            </select>
            <select
              aria-label={t('Sévérité des alertes', 'Alert severity')}
              className="min-h-11 rounded-lg border border-slate-700 bg-slate-950 p-2"
              value={severity}
              onChange={(event) => setSeverity(event.target.value)}
            >
              <option value="all">{t('Toutes les sévérités', 'All severities')}</option>
              {severities.map((key) => (
                <option key={key} value={key}>
                  {level(key)}
                </option>
              ))}
            </select>
          </div>
          <p className="text-xs text-slate-400" aria-live="polite">
            {filtered.length} / {alerts.length} {t('alertes fictives', 'synthetic alerts')}
          </p>
          {!filtered.length && (
            <EmptyState>
              {t(
                'Aucune alerte correspondante. Modifiez les filtres.',
                'No matching alerts. Change the filters.',
              )}
            </EmptyState>
          )}
          {filtered.map((alert) => (
            <article
              key={alert.id}
              aria-label={`${localize(alert.title)} #${alert.id}`}
              className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 py-5"
            >
              <div className="min-w-0">
                <h3 className="break-words">{localize(alert.title)}</h3>
                <p className="mt-1 break-words text-xs text-slate-500">{localize(alert.detail)}</p>
                <p className="mt-2 text-xs text-amber-200">
                  #{alert.id} · {level(alert.severity)} ·{' '}
                  {alert.resolved
                    ? t('Résolue', 'Resolved')
                    : alert.acknowledged
                      ? t('Acquittée', 'Acknowledged')
                      : t('Ouverte', 'Open')}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <PermissionButton
                  action="alerts.respond"
                  className={button}
                  disabled={alert.acknowledged || alert.resolved}
                  onClick={() => {
                    setAlerts((items) =>
                      items.map((item) =>
                        item.id === alert.id ? { ...item, acknowledged: true } : item,
                      ),
                    )
                    act(t('Alerte fictive acquittée', 'Synthetic alert acknowledged'))
                  }}
                >
                  {alert.acknowledged
                    ? t('Acquittée', 'Acknowledged')
                    : t('Acquitter', 'Acknowledge')}
                </PermissionButton>
                <PermissionButton
                  action="alerts.respond"
                  className={button}
                  disabled={alert.resolved}
                  onClick={() => {
                    setAlerts((items) =>
                      items.map((item) =>
                        item.id === alert.id ? { ...item, resolved: true } : item,
                      ),
                    )
                    act(t('Alerte fictive résolue', 'Synthetic alert resolved'))
                  }}
                >
                  {alert.resolved ? t('Résolue', 'Resolved') : t('Résoudre', 'Resolve')}
                </PermissionButton>
              </div>
            </article>
          ))}
        </section>
      </LoadScenario>
    </div>
  )
}
