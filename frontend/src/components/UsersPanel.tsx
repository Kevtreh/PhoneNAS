import AuditPanel from './AuditPanel'
import { useCallback, useEffect, useState } from 'react'

type User = { id: number; username: string; role: string; is_active: boolean }

export default function UsersPanel({ token }: { token: string }) {
  const [users, setUsers] = useState<User[]>([])
  const [admin, setAdmin] = useState<number | null>(null)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('reader')
  const load = useCallback(
    async (signal?: AbortSignal) => {
      const response = await fetch('/api/v1/users', {
        headers: { Authorization: `Bearer ${token}` },
        signal,
      })
      if (!response.ok) throw new Error('Liste inaccessible')
      setUsers((await response.json()) as User[])
    },
    [token],
  )

  useEffect(() => {
    const controller = new AbortController()
    setAdmin(null)
    setUsers([])
    void fetch('/api/v1/auth/me', {
      headers: { Authorization: `Bearer ${token}` },
      signal: controller.signal,
    })
      .then(async (response) => {
        if (!response.ok) return
        const identity = (await response.json()) as User
        if (identity.role === 'admin') {
          setAdmin(identity.id)
          await load(controller.signal)
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setMessage('Gestion des comptes indisponible')
      })
    return () => controller.abort()
  }, [token, load])

  async function create(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    try {
      const response = await fetch('/api/v1/users', {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password, role }),
      })
      setPassword('')
      if (!response.ok) throw new Error('Création refusée : vérifier le nom et les droits')
      setUsername('')
      setMessage('Compte créé')
      await load()
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Erreur réseau')
    } finally {
      setBusy(false)
      setPassword('')
    }
  }

  async function change(user: User, patch: { role?: string; is_active?: boolean }) {
    if (
      !window.confirm(
        `Confirmer la modification du compte ${user.username} ? Ses sessions seront révoquées.`,
      )
    )
      return
    setBusy(true)
    try {
      const response = await fetch(`/api/v1/users/${user.id}`, {
        method: 'PATCH',
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify(patch),
      })
      if (!response.ok) throw new Error('Modification refusée')
      setMessage('Compte modifié ; sessions révoquées')
      await load()
    } catch {
      setMessage('Modification non confirmée par le serveur')
    } finally {
      setBusy(false)
    }
  }

  if (admin === null) return null
  return (
    <section className="space-y-5 rounded-xl border border-neutral-800 p-5">
      <h2 className="text-xl font-semibold">Gestion des comptes</h2>
      {message && (
        <p role="status" className="text-teal-300">
          {message}
        </p>
      )}
      <div className="overflow-auto">
        <table className="w-full text-left">
          <caption className="text-left text-sm text-neutral-400">
            100 premiers comptes — droits contrôlés côté serveur
          </caption>
          <thead>
            <tr>
              <th scope="col">Compte</th>
              <th scope="col">Rôle</th>
              <th scope="col">État</th>
              <th scope="col">Action</th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => (
              <tr key={user.id} className="border-t border-neutral-800">
                <td className="py-3">{user.username}</td>
                <td>
                  <select
                    aria-label={`Rôle de ${user.username}`}
                    className="rounded bg-neutral-800 p-2"
                    value={user.role}
                    disabled={busy || user.id === admin}
                    onChange={(event) => {
                      void change(user, { role: event.target.value })
                    }}
                  >
                    <option value="reader">Lecteur</option>
                    <option value="operator">Opérateur</option>
                    <option value="admin">Administrateur</option>
                  </select>
                </td>
                <td>{user.is_active ? 'Actif' : 'Désactivé'}</td>
                <td>
                  <button
                    disabled={busy || user.id === admin}
                    onClick={() => {
                      void change(user, { is_active: !user.is_active })
                    }}
                  >
                    {user.is_active ? 'Désactiver' : 'Réactiver'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <form
        className="flex flex-wrap items-end gap-4"
        onSubmit={(event) => {
          void create(event)
        }}
      >
        <label>
          Nouveau compte
          <input
            className="block rounded bg-neutral-800 p-2"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
            pattern="[a-zA-Z0-9_.-]+"
            maxLength={64}
            autoComplete="off"
          />
        </label>
        <label>
          Mot de passe initial
          <input
            className="block rounded bg-neutral-800 p-2"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={12}
            maxLength={256}
            autoComplete="new-password"
          />
        </label>
        <label>
          Rôle initial
          <select
            className="block rounded bg-neutral-800 p-2"
            value={role}
            onChange={(e) => setRole(e.target.value)}
          >
            <option value="reader">Lecteur</option>
            <option value="operator">Opérateur</option>
            <option value="admin">Administrateur</option>
          </select>
        </label>
        <button disabled={busy} className="rounded bg-teal-400 p-2 font-semibold text-neutral-950">
          Créer le compte
        </button>
      </form>
      <AuditPanel token={token} />
    </section>
  )
}
