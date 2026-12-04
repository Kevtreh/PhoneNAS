import { useState } from 'react'

type Profile = {
  name: string
  root: string
  path: string
  cron: string
  enabled: boolean
  max_bytes: number
}
type Run = {
  id: string
  profile: string
  operation: string
  status: string
  started_at: string
  bytes: number
}
export default function NasBackupsPanel({ token }: { token: string }) {
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [runs, setRuns] = useState<Run[]>([])
  const [enabled, setEnabled] = useState(false)
  const [canWrite, setCanWrite] = useState(false)
  const [busy, setBusy] = useState(false)
  const [destination, setDestination] = useState('restauration')
  const [message, setMessage] = useState('')
  async function api(path: string, body?: object) {
    const response = await fetch(`/api/v1/nas/backups${path}`, {
      method: body ? 'POST' : 'GET',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      ...(body ? { body: JSON.stringify(body) } : {}),
    })
    if (!response.ok)
      throw new Error(
        `Opération refusée ou résultat indisponible (${response.status}). Relire les rapports avant tout nouvel essai.`,
      )
    return response
  }
  async function refresh() {
    const response = await fetch('/api/v1/auth/me', {
      headers: { Authorization: `Bearer ${token}` },
    })
    if (!response.ok) throw new Error('Authentification requise')
    const me = (await response.json()) as { role: string }
    setCanWrite(['operator', 'admin'].includes(me.role))
    const data = (await (await api('')).json()) as { enabled: boolean; profiles: Profile[] }
    setEnabled(data.enabled)
    setProfiles(data.profiles)
    setRuns((await (await api('/runs')).json()) as Run[])
  }
  async function perform(action: () => Promise<void>) {
    setBusy(true)
    setMessage('')
    try {
      await action()
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Résultat inconnu ; relire les rapports.')
    } finally {
      setBusy(false)
    }
  }
  function execute(profile: string, operation: string, snapshot = '') {
    if (
      !window.confirm(
        operation === 'restore'
          ? `Restaurer dans le nouveau dossier ${destination} sans écraser l’existant ? Une restauration partielle reste visible si elle échoue.`
          : `Confirmer ${operation} du profil ${profile} ? Le NAS est occupé durant l’opération.`,
      )
    )
      return
    void perform(async () => {
      const result = (await (
        await api(`/${encodeURIComponent(profile)}/run`, {
          operation,
          snapshot,
          destination: operation === 'restore' ? destination : '',
          confirm: true,
        })
      ).json()) as Run
      await refresh()
      setMessage(
        `Rapport ${result.id} : ${result.status}. Seul « ok » indique une comparaison SHA-256 réussie ; vérifier le contenu restauré avant de supprimer une source.`,
      )
    })
  }
  return (
    <section
      className="space-y-3 rounded-xl border border-neutral-800 p-5"
      aria-label="Sauvegardes NAS"
    >
      <h2 className="text-xl font-semibold">Sauvegardes et intégrité</h2>
      <p>
        Profils locaux rsync configurés par l’administrateur. Aucun export cloud, aucune suppression
        automatique. Planification UTC ; occurrences manquées non rejouées.
      </p>
      <button disabled={busy} onClick={() => void perform(refresh)}>
        Lire les profils et rapports
      </button>
      <p>Sauvegardes serveur : {enabled ? 'autorisées' : 'désactivées ou non chargées'}</p>
      <ul>
        {profiles.map((profile) => (
          <li key={profile.name}>
            {profile.name} — {profile.root}/{profile.path} — cron UTC {profile.cron} — planification{' '}
            {profile.enabled ? 'activée' : 'désactivée'} — budget {profile.max_bytes} octets
            {canWrite && (
              <button disabled={busy || !enabled} onClick={() => execute(profile.name, 'backup')}>
                Sauvegarder {profile.name}
              </button>
            )}
          </li>
        ))}
      </ul>
      {canWrite && (
        <label>
          Nouveau dossier de restauration (relatif à la racine du profil)
          <input
            value={destination}
            maxLength={1024}
            onChange={(event) => setDestination(event.target.value)}
          />
        </label>
      )}
      <ul>
        {runs.map((run) => (
          <li key={run.id}>
            {run.profile} — {run.operation} — {run.status} — {run.started_at} — {run.bytes} octets —
            ID {run.id}
            {canWrite && run.operation === 'backup' && run.status === 'ok' && (
              <>
                <button
                  disabled={busy || !enabled}
                  onClick={() => execute(run.profile, 'verify', run.id)}
                >
                  Vérifier {run.id}
                </button>
                <button
                  disabled={busy || !enabled || !destination}
                  onClick={() => execute(run.profile, 'restore', run.id)}
                >
                  Restaurer {run.id}
                </button>
              </>
            )}
          </li>
        ))}
      </ul>
      <p role="status">{message}</p>
      <p>
        Snapshots locaux non chiffrés : conserver sur stockage privé. Un échec ou une interruption
        ne vaut jamais sauvegarde validée. Les copies partielles restent pour inspection ; pas de
        purge automatique.
      </p>
    </section>
  )
}
