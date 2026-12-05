import { useEffect, useState } from 'react'

export default function SharedFile() {
  const [token] = useState(() => window.location.hash.slice(1))
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  useEffect(() => {
    // Ne conserver le jeton ni en historique courant, ni en query, ni en storage.
    window.history.replaceState(null, '', window.location.pathname)
  }, [])
  async function download() {
    setBusy(true)
    setMessage('')
    try {
      if (!/^[A-Za-z0-9_-]{43}$/.test(token))
        throw new Error('Lien absent ou invalide. Ouvrir à nouveau le lien complet reçu.')
      const response = await fetch('/api/v1/nas/shares/download', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'omit',
        referrerPolicy: 'no-referrer',
        body: JSON.stringify({ token, password }),
      })
      setPassword('')
      if (!response.ok)
        throw new Error(
          response.status === 429
            ? 'Trop de demandes ; attendre une minute.'
            : 'Partage indisponible, expiré ou accès refusé.',
        )
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = 'shared-file.bin'
      anchor.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
      setMessage(
        'Téléchargement demandé. La tentative est consommée, même si elle est interrompue ; aucune livraison complète n’est garantie.',
      )
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Résultat inconnu ; vérifier avant nouvel essai.',
      )
    } finally {
      setBusy(false)
    }
  }
  return (
    <main className="mx-auto max-w-xl space-y-5 p-6">
      <h1 className="text-2xl font-semibold">Fichier partagé PhoneNAS</h1>
      <p>
        Lecture seule. Ce lien fonctionne uniquement si cette instance NAS est accessible sur votre
        réseau autorisé ; aucun tunnel Internet n’est créé.
      </p>
      <p>
        Chaque demande acceptée consomme une tentative, même interrompue. Ne pas transmettre ce lien
        à une personne non autorisée. Taille maximum : 64 Mio.
      </p>
      <form
        onSubmit={(event) => {
          event.preventDefault()
          void download()
        }}
      >
        <label>
          Mot de passe du partage (si requis)
          <input
            type="password"
            maxLength={128}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="off"
          />
        </label>
        <button disabled={busy}>Télécharger le fichier partagé</button>
      </form>
      <p role="status">{message}</p>
    </main>
  )
}
