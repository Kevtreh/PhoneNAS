import { useState } from 'react'

type Checks = {
  enabled: boolean
  stale: boolean
  items: { name: string; kind: string; healthy: number | null }[]
}
type Advice = {
  sample_stale: boolean
  battery_history_sufficient: boolean
  recommendations: string[]
  storage: {
    source: string
    forecast: { days_until_full: number | null; r_squared: number | null; reason: string }
  }[]
}
type Processes = {
  status: string
  sample_window_s: number
  items: {
    pid: number
    cpu_percent_one_core: number | null
    rss_bytes: number
    suggestion: string
  }[]
}
export default function DiagnosticsPanel({ token }: { token: string }) {
  const [checks, setChecks] = useState<Checks | null>(null)
  const [advice, setAdvice] = useState<Advice | null>(null)
  const [processes, setProcesses] = useState<Processes | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function get(path: string) {
    const response = await fetch(`/api/v1${path}`, {
      headers: { Authorization: `Bearer ${token}` },
    })
    if (!response.ok) throw new Error()
    return (await response.json()) as unknown
  }
  async function load(processOnly = false) {
    setBusy(true)
    setError('')
    if (processOnly) setProcesses(null)
    else {
      setAdvice(null)
      setChecks(null)
    }
    try {
      if (processOnly) setProcesses((await get('/system/process-advice')) as Processes)
      else {
        const [a, c] = await Promise.all([get('/system/advisory'), get('/health-checks')])
        setAdvice(a as Advice)
        setChecks(c as Checks)
      }
    } catch {
      setError('Diagnostic indisponible ou accès refusé. Aucun résultat à supposer.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <section
      className="space-y-3 rounded-xl border border-neutral-800 p-5"
      aria-label="Diagnostics et recommandations"
    >
      <h2 className="text-xl font-semibold">Diagnostics et recommandations</h2>
      <p>Aucune action automatique. Les conseils ne remplacent pas une vérification humaine.</p>
      <button disabled={busy} onClick={() => void load()}>
        Lire sondes et recommandations
      </button>
      <button disabled={busy} onClick={() => void load(true)}>
        Examiner les processus locaux
      </button>
      {error && <p role="status">{error}</p>}
      {checks && (
        <div>
          <h3>Sondes personnalisées</h3>
          <p>
            {checks.enabled
              ? 'Sondes autorisées côté serveur.'
              : 'Sondes désactivées côté serveur.'}{' '}
            {checks.stale ? 'Mesures périmées ou absentes.' : 'Échantillon récent.'}
          </p>
          <ul>
            {checks.items.map((check) => (
              <li key={check.name}>
                {check.name} ({check.kind}) :{' '}
                {check.healthy === 1 ? 'sain' : check.healthy === 0 ? 'échec observé' : 'inconnu'}
              </li>
            ))}
          </ul>
          <p>
            Configurer PHONENAS_HEALTH_CHECKS dans l’environnement serveur puis redémarrer lors
            d’une maintenance autorisée. Types : HTTP, TCP ou service.status. Les destinations et
            commandes libres ne sont pas acceptées dans cette interface.
          </p>
        </div>
      )}
      {advice && (
        <div>
          <h3>Prévision disque et conseils</h3>
          {advice.sample_stale && <p>Mesures instantanées absentes ou périmées.</p>}
          <ul>
            {advice.storage.map((item) => (
              <li key={item.source}>
                {item.source} :{' '}
                {item.forecast.days_until_full === null
                  ? `prévision indisponible (${item.forecast.reason})`
                  : `plein dans environ ${item.forecast.days_until_full} jours (R² ${item.forecast.r_squared})`}
              </li>
            ))}
          </ul>
          <p>
            Estimation linéaire sur sept jours observés, pas une garantie. Un changement d’usage
            invalide la tendance.
          </p>
          {!advice.battery_history_sufficient && (
            <p>
              Critère batterie pleine 72 h non établi ; aucune recommandation de charge déduite.
            </p>
          )}
          <ul>
            {advice.recommendations.map((text) => (
              <li key={text}>{text}</li>
            ))}
          </ul>
          {!advice.recommendations.length && (
            <p>Aucune recommandation établie avec les données disponibles.</p>
          )}
        </div>
      )}
      {processes && (
        <div>
          <h3>Processus gourmands</h3>
          <p>
            État : {processes.status} ; fenêtre {processes.sample_window_s} s. Top 20 des processus
            du même UID ; permissions Android et limites peuvent masquer des processus.
          </p>
          <p>
            CPU relatif à un cœur (peut dépasser 100 %), mesure courte indicative ; RSS non
            additionnable comme mémoire exclusive. Aucun nom/argument sensible exposé. Aucun bouton
            kill.
          </p>
          <ul>
            {processes.items.map((item) => (
              <li key={item.pid}>
                PID {item.pid} — CPU{' '}
                {item.cpu_percent_one_core === null ? 'inconnu' : `${item.cpu_percent_one_core} %`}{' '}
                — RSS {item.rss_bytes} octets — {item.suggestion}
              </li>
            ))}
          </ul>
        </div>
      )}
      <details>
        <summary>Déclarer un service sans modifier le code</summary>
        <p>
          Dans l’environnement serveur privé, ajouter son nom runit à PHONENAS_SUPERVISED_SERVICES
          (tableau JSON, huit noms maximum). Redémarrer l’application pendant une maintenance
          autorisée. Le service doit déjà exister ; PhoneNAS ne l’installe pas. Aucun accès shell
          libre.
        </p>
        <p>
          La supervision n’autorise pas sa mutation : PHONENAS_MANAGED_SERVICES et
          PHONENAS_SERVICE_ACTIONS_ENABLED restent des autorisations séparées. Voir
          docs/ADMINISTRATION_SERVICES.md.
        </p>
      </details>
    </section>
  )
}
