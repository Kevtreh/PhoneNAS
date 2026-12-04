import { useState } from 'react'

type Share = {
  id: string
  root: string
  path: string
  expires_at: string
  downloads: number
  max_downloads: number
  password_protected: boolean
  revoked: boolean
}
export default function NasSharesPanel({ token }: { token: string }) {
  const [root, setRoot] = useState('')
  const [path, setPath] = useState('')
  const [password, setPassword] = useState('')
  const [expires, setExpires] = useState(3600)
  const [limit, setLimit] = useState(1)
  const [data, setData] = useState<{ enabled: boolean; items: Share[] } | null>(null)
  const [canWrite, setCanWrite] = useState(false)
  const [link, setLink] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  async function api(path: string, init: RequestInit = {}) {
    const response = await fetch(`/api/v1${path}`, {
      ...init,
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    })
    if (!response.ok) throw new Error(`Partage refusé ou indisponible (${response.status}).`)
    return response
  }
  async function refresh() {
    const user = (await (await api('/auth/me')).json()) as { role: string }
    const allowed = ['admin', 'operator'].includes(user.role)
    setCanWrite(allowed)
    if (!allowed) {
      setData(null)
      setMessage('Gestion des partages réservée aux opérateurs et administrateurs.')
      return
    }
    setData((await (await api('/nas/shares')).json()) as { enabled: boolean; items: Share[] })
  }
  async function perform(action: () => Promise<void>) {
    setBusy(true)
    setMessage('')
    try {
      await action()
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Résultat inconnu ; vérifier avant nouvel essai.',
      )
    } finally {
      setBusy(false)
    }
  }
  return (
    <section
      className="space-y-3 rounded-xl border border-neutral-800 p-5"
      aria-label="Partages temporaires NAS"
    >
      <h2 className="text-xl font-semibold">Partages temporaires NAS</h2>
      <button disabled={busy} onClick={() => void perform(refresh)}>
        Lire mes partages
      </button>
      <p role="status">{message}</p>
      {data && (
        <>
          <p>
            Partages serveur : {data.enabled ? 'autorisés' : 'désactivés'}. Maximum 64 Mio, huit
            liens actifs par compte. Le partage ne crée aucune accessibilité distante.
          </p>
          {canWrite && (
            <form
              onSubmit={(event) => {
                event.preventDefault()
                if (
                  !window.confirm(
                    'Créer un droit de lecture temporaire sur ce fichier privé ? Toute personne possédant le lien et son éventuel mot de passe pourra le demander sur le réseau autorisé.',
                  )
                )
                  return
                setLink('')
                void perform(async () => {
                  const result = (await (
                    await api('/nas/shares', {
                      method: 'POST',
                      body: JSON.stringify({
                        root,
                        path,
                        expires_s: expires,
                        max_downloads: limit,
                        password: password || null,
                        confirm: true,
                      }),
                    })
                  ).json()) as { fragment: string }
                  setPassword('')
                  await refresh()
                  setLink(`${window.location.origin}/shared#${result.fragment}`)
                  setMessage(
                    'Lien affiché une seule fois ; conserver uniquement chez les destinataires autorisés.',
                  )
                })
              }}
            >
              <fieldset disabled={busy || !data.enabled} className="space-x-3">
                <legend>Créer un partage en lecture seule</legend>
                <label>
                  Alias de racine{' '}
                  <input
                    required
                    maxLength={32}
                    value={root}
                    onChange={(event) => setRoot(event.target.value)}
                  />
                </label>
                <label>
                  Chemin relatif du fichier{' '}
                  <input
                    required
                    maxLength={1024}
                    value={path}
                    onChange={(event) => setPath(event.target.value)}
                  />
                </label>
                <label>
                  Expiration (secondes){' '}
                  <input
                    type="number"
                    required
                    min={60}
                    max={604800}
                    value={expires}
                    onChange={(event) => setExpires(Number(event.target.value))}
                  />
                </label>
                <label>
                  Demandes acceptées maximum{' '}
                  <input
                    type="number"
                    required
                    min={1}
                    max={100}
                    value={limit}
                    onChange={(event) => setLimit(Number(event.target.value))}
                  />
                </label>
                <label>
                  Mot de passe optionnel (12 caractères minimum)
                  <input
                    type="password"
                    minLength={12}
                    maxLength={128}
                    autoComplete="new-password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                  />
                </label>
                <button>Créer le lien confirmé</button>
              </fieldset>
            </form>
          )}
          {link && (
            <div>
              <p>
                Secret de partage : ne pas copier dans un ticket, un journal ou une capture
                publique.
              </p>
              <a href={link} rel="noreferrer">
                {link}
              </a>
              <button onClick={() => setLink('')}>Masquer le lien</button>
            </div>
          )}
          <ul>
            {data.items.map((item) => (
              <li key={item.id}>
                {item.root}/{item.path} — expiration {item.expires_at} — {item.downloads}/
                {item.max_downloads} demandes —{' '}
                {item.password_protected ? 'mot de passe requis' : 'sans mot de passe'} —{' '}
                {item.revoked ? 'révoqué' : 'non révoqué'}
                {!item.revoked && (
                  <button
                    disabled={busy}
                    onClick={() =>
                      void perform(async () => {
                        await api(`/nas/shares/${item.id}`, { method: 'DELETE' })
                        await refresh()
                        setLink('')
                      })
                    }
                  >
                    Révoquer {item.path}
                  </button>
                )}
              </li>
            ))}
          </ul>
          <p>
            La limite compte les tentatives réservées avant le premier octet, pas les
            téléchargements achevés. Un fichier modifié ou déplacé invalide le lien. Révoquer
            n’annule pas un flux déjà autorisé.
          </p>
        </>
      )}
    </section>
  )
}
