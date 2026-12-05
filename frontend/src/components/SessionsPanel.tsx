import { useState } from 'react'

type Session = { id: string; expires_at: string; current: boolean }
export default function SessionsPanel({ token }: { token: string }) {
  const [items, setItems] = useState<Session[]>([])
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  async function api(path: string, method = 'GET') {
    const response = await fetch(`/api/v1/auth/sessions${path}`, {
      method,
      headers: { Authorization: `Bearer ${token}` },
    })
    if (!response.ok)
      throw new Error(
        `Session refusée ou résultat inconnu (${response.status}). Reconnectez-vous si nécessaire.`,
      )
    return response
  }
  async function refresh() {
    setItems(((await (await api('')).json()) as { items: Session[] }).items)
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
      aria-label="Mes sessions"
    >
      <h2 className="text-xl font-semibold">Mes sessions actives</h2>
      <p>
        Accès limité à vos propres sessions, quel que soit le rôle. Catalogue limité à 100 entrées.
        Aucun jeton de connexion n’est affiché.
      </p>
      <button disabled={busy} onClick={() => void perform(refresh)}>
        Lire mes sessions
      </button>
      <ul>
        {items.map((item) => (
          <li key={item.id}>
            {item.current ? 'Session courante' : 'Autre session'} — expiration {item.expires_at}
            <button
              disabled={busy}
              onClick={() => {
                if (
                  !window.confirm(
                    item.current
                      ? 'Révoquer la session courante ? Une reconnexion sera nécessaire.'
                      : 'Révoquer cette session et son rafraîchissement ?',
                  )
                )
                  return
                void perform(async () => {
                  await api(`/${encodeURIComponent(item.id)}`, 'DELETE')
                  if (item.current) {
                    setItems([])
                    setMessage('Session courante révoquée. Reconnectez-vous.')
                    return
                  }
                  await refresh()
                  setMessage('Session révoquée côté serveur.')
                })
              }}
            >
              Révoquer {item.current ? 'la session courante' : item.id}
            </button>
          </li>
        ))}
      </ul>
      <p role="status">{message}</p>
      <p>
        Une révocation interdit les nouvelles requêtes avec les jetons associés ; elle ne coupe pas
        instantanément un flux déjà ouvert. La déconnexion globale révoque toutes vos sessions, y
        compris celles hors catalogue.
      </p>
    </section>
  )
}
