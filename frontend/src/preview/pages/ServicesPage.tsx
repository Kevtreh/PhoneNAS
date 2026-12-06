import EmptyState from '../components/EmptyState'
import HealthPanel from '../services/HealthPanel'
import LoadScenario from '../monitoring/LoadScenario'
import { useProtectedState } from '../access/useProtectedState'
import PermissionButton from '../access/PermissionButton'
import { useRef, useState } from 'react'
import Overlay from '../components/Overlay'
import { saveBlob } from '../pdf'
import {
  initialLogs,
  isServiceName,
  serviceDetails,
  type Level,
  type Message,
  type ServiceName,
} from '../services/data'
import type { DemoState } from '../hooks/useDemoState'
export default function ServicesPage({ model }: { model: DemoState }) {
  const { section, services, setServices, t, act, card, button } = model
  const [selected, setSelected] = useState<ServiceName | null>(null)
  const [view, setView] = useState<'details' | 'logs' | 'ports'>('details')
  const [query, setQuery] = useState('')
  const [level, setLevel] = useState('all')
  const [logs, setLogs] = useProtectedState('services.control', initialLogs)
  const [generation, setGeneration] = useProtectedState<Record<ServiceName, number>>(
    'services.control',
    {
      'phonenas-api': 0,
      nginx: 0,
      'rsync-backup': 0,
    },
  )
  const nextLog = useRef(3)
  const messages: Record<Message, string> = {
    ready: t('Service fictif prêt', 'Synthetic service ready'),
    check: t('Vérification fictive réussie · 200 OK', 'Synthetic check passed · 200 OK'),
    sample: t('Exemple de diagnostic sans effet réel', 'Diagnostic sample with no actual effect'),
    start: t('Démarrage simulé', 'Simulated start'),
    stop: t('Arrêt simulé', 'Simulated stop'),
    restart: t('Redémarrage simulé', 'Simulated restart'),
  }
  function append(name: ServiceName, message: Message, entryLevel: Level = 'INFO') {
    const id = nextLog.current++
    setLogs((rows) => ({
      ...rows,
      [name]: [...rows[name], { id, level: entryLevel, message }].slice(-50),
    }))
  }
  function change(name: ServiceName, restart = false) {
    model.runHeavy(() => {
      const current = services.find((service) => service.name === name)
      if (!current || (restart && !current.running)) return
      const running = restart || !current.running
      setServices((rows) => rows.map((row) => (row.name === name ? { ...row, running } : row)))
      if (running) setGeneration((rows) => ({ ...rows, [name]: rows[name] + 1 }))
      append(name, restart ? 'restart' : running ? 'start' : 'stop')
      act(
        t(
          'Action service appliquée en simulation sans commande réelle',
          'Synthetic service action applied without actual command',
        ),
      )
    })
  }
  function open(name: ServiceName, nextView: typeof view) {
    setSelected(name)
    setView(nextView)
    setQuery('')
    setLevel('all')
  }
  const current = services.find((service) => service.name === selected)
  const metadata = selected ? serviceDetails[selected] : null
  const filtered = selected
    ? logs[selected].filter(
        (row) =>
          (level === 'all' || row.level === level) &&
          messages[row.message].toLowerCase().includes(query.trim().toLowerCase()),
      )
    : []
  const pid = (name: ServiceName, running: boolean) =>
    running ? serviceDetails[name].pid + generation[name] : '—'
  const minutes = (name: ServiceName, running: boolean) =>
    running ? (generation[name] ? 0 : serviceDetails[name].minutes) : null
  return (
    <div hidden={section !== 'Services'}>
      <LoadScenario english={model.english}>
        <section className={card}>
          <h2 className="mb-4">{t('Services simulés', 'Simulated services')}</h2>
          <p className="mb-4 text-xs text-amber-200">
            {t(
              'Liste fermée. PID, durées, journaux et ports fictifs ; aucune lecture du téléphone ni commande exécutée. Les durées ne sont pas des compteurs temps réel.',
              'Closed list. Synthetic PIDs, durations, logs and ports; no phone reads or commands executed. Durations are not real-time counters.',
            )}
          </p>
          {services.map((service) => {
            if (!isServiceName(service.name)) return null
            const name = service.name
            return (
              <article
                aria-label={`${t('Actions du service', 'Service actions')} ${name}`}
                key={name}
                className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-800 py-5"
              >
                <div>
                  <h3 className="font-semibold">{name}</h3>
                  <p
                    className={`mt-1 text-xs ${service.running ? 'text-teal-300' : 'text-slate-500'}`}
                  >
                    {service.running ? t('En cours', 'Running') : t('Arrêté', 'Stopped')}
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    PID : {pid(name, service.running)} · {t('Durée fictive', 'Synthetic uptime')} :{' '}
                    {minutes(name, service.running) ?? '—'} {service.running ? 'min' : ''}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <PermissionButton
                    action="services.control"
                    className={button}
                    disabled={model.maintenance}
                    onClick={() => change(name)}
                  >
                    {service.running ? t('Arrêter', 'Stop') : t('Démarrer', 'Start')}
                  </PermissionButton>
                  <PermissionButton
                    action="services.control"
                    className={button}
                    disabled={model.maintenance || !service.running}
                    onClick={() => change(name, true)}
                  >
                    {t('Redémarrer', 'Restart')}
                  </PermissionButton>
                  <button className={button} onClick={() => open(name, 'details')}>
                    {t('Détails', 'Details')}
                  </button>
                  <button className={button} onClick={() => open(name, 'logs')}>
                    Logs
                  </button>
                </div>
              </article>
            )
          })}
        </section>
        <HealthPanel model={model} />
      </LoadScenario>
      {selected && current && metadata && (
        <Overlay
          title={`${t('Service fictif', 'Synthetic service')} · ${selected}`}
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          titleId="service-details-title"
          onClose={() => setSelected(null)}
        >
          <div className="mb-5 flex flex-wrap gap-2">
            {(['details', 'logs', 'ports'] as const).map((key) => (
              <button
                key={key}
                aria-pressed={view === key}
                className={`${button} ${view === key ? 'text-teal-300' : ''}`}
                onClick={() => setView(key)}
              >
                {key === 'details'
                  ? t('Détails', 'Details')
                  : key === 'logs'
                    ? 'Logs'
                    : t('Ports simulés', 'Synthetic ports')}
              </button>
            ))}
          </div>
          {view === 'details' && (
            <>
              <dl className="space-y-3 text-sm">
                <div>
                  <dt>{t('État fictif', 'Synthetic state')}</dt>
                  <dd>{current.running ? t('En cours', 'Running') : t('Arrêté', 'Stopped')}</dd>
                </div>
                <div>
                  <dt>PID</dt>
                  <dd>{pid(selected, current.running)}</dd>
                </div>
                <div>
                  <dt>{t('Durée fictive', 'Synthetic uptime')}</dt>
                  <dd>
                    {minutes(selected, current.running) ?? '—'} {current.running ? 'min' : ''}
                  </dd>
                </div>
                <div>
                  <dt>
                    {t(
                      'Générations simulées depuis ouverture',
                      'Simulated generations since page load',
                    )}
                  </dt>
                  <dd>{generation[selected]}</dd>
                </div>
              </dl>
              <p className="text-xs text-slate-400">
                {t(
                  'Démarrer ou redémarrer change le PID fictif et remet la durée à zéro. Aucun contrôle de santé ni réparation automatique réels.',
                  'Start or restart changes the synthetic PID and resets uptime to zero. No actual health checks or automatic repair.',
                )}
              </p>
            </>
          )}
          {view === 'ports' && (
            <div className="text-sm">
              <p className="mb-4 text-xs text-amber-200">
                {t(
                  'Association prédéfinie, pas de scan ni de lecture /proc, DNS ou réseau.',
                  'Predefined association, no scan or /proc, DNS or network reads.',
                )}
              </p>
              {!current.running ? (
                <p>
                  {t(
                    'Service arrêté : aucun port en écoute dans ce scénario.',
                    'Stopped service: no listening port in this scenario.',
                  )}
                </p>
              ) : metadata.port ? (
                <p>
                  192.0.2.20:{metadata.port} · {metadata.protocol} · LISTEN · PID{' '}
                  {pid(selected, true)}
                </p>
              ) : (
                <p>
                  {t(
                    'Tâche batch fictive : aucun port déclaré.',
                    'Synthetic batch task: no declared port.',
                  )}
                </p>
              )}
              <p className="mt-3 text-xs text-slate-400">
                {t(
                  'Adresse de documentation, pas une cible de connexion. Ce tableau ne prouve aucune exposition réelle.',
                  'Documentation address, not a connection target. This table proves no actual exposure.',
                )}
              </p>
            </div>
          )}
          {view === 'logs' && (
            <div className="space-y-4">
              <p className="text-xs text-slate-400">
                {t(
                  'Jusqu’à 50 entrées par service, ordonnées du plus ancien au plus récent. Aucun tail temps réel ni log personnel.',
                  'Up to 50 entries per service, oldest to newest. No real-time tail or personal logs.',
                )}
              </p>
              <input
                type="search"
                aria-label={t('Rechercher dans les logs', 'Search logs')}
                placeholder={t('Rechercher…', 'Search…')}
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                className="min-h-11 w-full rounded-lg border border-slate-700 bg-slate-950 p-2"
              />
              <select
                aria-label={t('Niveau des logs', 'Log level')}
                value={level}
                onChange={(event) => setLevel(event.target.value)}
                className="min-h-11 w-full rounded-lg border border-slate-700 bg-slate-950 p-2"
              >
                <option value="all">{t('Tous les niveaux', 'All levels')}</option>
                {['INFO', 'WARN', 'ERROR'].map((key) => (
                  <option key={key} value={key}>
                    {key}
                  </option>
                ))}
              </select>
              <p className="text-xs text-slate-400">
                {filtered.length} / {logs[selected].length}{' '}
                {t('entrées fictives', 'synthetic entries')}
              </p>
              <div
                role="log"
                aria-label={t('Logs du service fictif', 'Synthetic service logs')}
                className="max-h-64 space-y-2 overflow-auto rounded-lg bg-slate-950 p-3 font-mono text-xs"
              >
                {filtered.length ? (
                  filtered.map((row) => (
                    <p key={row.id}>
                      #{row.id} · {row.level} · {messages[row.message]}
                    </p>
                  ))
                ) : (
                  <EmptyState>
                    {t('Aucune entrée correspondante.', 'No matching entries.')}
                  </EmptyState>
                )}
              </div>
              <div className="flex flex-wrap gap-2">
                <PermissionButton
                  action="services.control"
                  className={button}
                  onClick={() => append(selected, 'sample', 'ERROR')}
                >
                  {t('Ajouter une erreur fictive', 'Add sample error')}
                </PermissionButton>
                <button
                  className={button}
                  disabled={!filtered.length}
                  onClick={() => {
                    saveBlob(
                      `phonenas-${selected}-demo.log`,
                      new Blob(
                        [
                          filtered
                            .map((row) => `#${row.id} ${row.level} ${messages[row.message]}`)
                            .join('\n'),
                        ],
                        { type: 'text/plain' },
                      ),
                    )
                    act(
                      t(
                        'Logs fictifs filtrés exportés localement',
                        'Filtered synthetic logs exported locally',
                      ),
                    )
                  }}
                >
                  {t('Exporter les logs filtrés', 'Export filtered logs')}
                </button>
              </div>
            </div>
          )}
          <p className="mt-5 text-xs text-slate-500">
            {t(
              'Lecture disponible pendant la maintenance. État et historique réinitialisés au rechargement.',
              'Viewing available during maintenance. Reload resets state and history.',
            )}
          </p>
        </Overlay>
      )}
    </div>
  )
}
