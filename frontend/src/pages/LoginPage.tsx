import { useState } from 'react'

export default function LoginPage({
  onLogin,
  error,
}: {
  onLogin: (token: string) => void
  error: string
}) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [otp, setOtp] = useState('')
  const [rememberMe, setRememberMe] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  async function login(event: React.FormEvent) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setMessage('')
    try {
      const response = await fetch('/api/v1/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password, otp, remember_me: rememberMe }),
      })
      if (!response.ok)
        throw new Error(
          response.status === 429
            ? 'Trop de tentatives. Réessayez dans 15 minutes.'
            : 'Connexion refusée',
        )
      const data = (await response.json()) as { access_token: string }
      onLogin(data.access_token)
    } catch (failure) {
      setMessage(failure instanceof Error ? failure.message : 'Serveur inaccessible')
    } finally {
      setPassword('')
      setOtp('')
      setBusy(false)
    }
  }
  return (
    <section aria-label="Connexion PhoneNAS" className="space-y-5">
      {(message || error) && (
        <p role="alert" className="rounded bg-red-950 p-4 text-red-200">
          {message || error}
        </p>
      )}
      <form
        onSubmit={(e) => {
          void login(e)
        }}
        className="mx-auto max-w-sm space-y-5 rounded-xl border border-neutral-800 bg-neutral-900 p-6"
      >
        <h2 className="text-xl font-semibold">Connexion sécurisée</h2>
        <label className="block">
          Utilisateur
          <input
            className="mt-2 w-full rounded bg-neutral-800 p-3"
            autoComplete="username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
            maxLength={64}
          />
        </label>
        <label className="block">
          Mot de passe
          <input
            className="mt-2 w-full rounded bg-neutral-800 p-3"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            maxLength={256}
          />
        </label>
        <label className="block">
          Code TOTP (si configuré)
          <input
            className="mt-2 w-full rounded bg-neutral-800 p-3"
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="[0-9]{6}"
            minLength={6}
            maxLength={6}
            value={otp}
            onChange={(event) => setOtp(event.target.value)}
          />
        </label>
        <label className="flex min-h-11 items-center gap-3">
          <input
            type="checkbox"
            checked={rememberMe}
            onChange={(event) => setRememberMe(event.target.checked)}
          />
          Rester connecté
        </label>
        <p className="text-sm text-neutral-400">
          À activer uniquement sur un appareil personnel. Sans cette option, le cookie est limité à
          la session du navigateur ; certains navigateurs restaurent les sessions.
        </p>
        <button
          disabled={busy}
          className="w-full rounded bg-teal-400 p-3 font-semibold text-neutral-950"
        >
          Se connecter
        </button>
        <p className="text-sm text-neutral-400">
          Compte initial créé localement avec la commande d’initialisation. Aucun compte par défaut.
        </p>
      </form>
    </section>
  )
}
