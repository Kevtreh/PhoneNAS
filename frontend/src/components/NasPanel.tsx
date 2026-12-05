import { useEffect, useState } from 'react'

type Entry = { name: string; kind: string; bytes: number | null }
type Trash = { id: string; root: string; path: string; status: string }
type Transfer = { id: string; file: File; offset: number }
type Reservation = {
  id: string
  root: string
  path: string
  size: number
  offset: number
  status: string
  expires_at: string
}
export default function NasPanel({ token }: { token: string }) {
  const [preview, setPreview] = useState<{ url: string; type: string; text: string } | null>(null)
  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview.url)
    },
    [preview],
  )
  const [duplicates, setDuplicates] = useState<{ bytes: number; paths: string[] }[]>([])
  const [storage, setStorage] = useState<{
    free_bytes: number
    total_bytes: number
    usb: boolean | null
  } | null>(null)
  const [roots, setRoots] = useState<string[]>([])
  const [root, setRoot] = useState('')
  const [path, setPath] = useState('')
  const [items, setItems] = useState<Entry[]>([])
  const [trash, setTrash] = useState<Trash[]>([])
  const [canWrite, setCanWrite] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [folder, setFolder] = useState('')
  const [reservations, setReservations] = useState<Reservation[]>([])
  const [transfer, setTransfer] = useState<Transfer | null>(null)
  async function api(url: string, init: RequestInit = {}) {
    const response = await fetch(`/api/v1${url}`, {
      ...init,
      headers: { Authorization: `Bearer ${token}`, ...(init.headers ?? {}) },
    })
    if (!response.ok)
      throw new Error(
        `NAS : requête refusée (${response.status}). Vérifier l’état avant de réessayer.`,
      )
    return response
  }
  async function refresh(selected = root, directory = path) {
    const response = await api(
      `/nas/entries?root=${encodeURIComponent(selected)}&path=${encodeURIComponent(directory)}`,
    )
    setItems(((await response.json()) as { items: Entry[] }).items)
    setTrash((await (await api('/nas/trash')).json()) as Trash[])
    setPath(directory)
  }
  async function perform(action: () => Promise<void>) {
    setBusy(true)
    setMessage('')
    try {
      await action()
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Résultat inconnu, vérifier avant nouvel essai.',
      )
    } finally {
      setBusy(false)
    }
  }
  async function open() {
    const identity = (await (await api('/auth/me')).json()) as { role: string }
    const data = (await (await api('/nas/roots')).json()) as {
      enabled: boolean
      items: string[]
      quota_bytes: number
      upload_max_bytes: number
    }
    setCanWrite(['admin', 'operator'].includes(identity.role))
    setRoots(data.items)
    setLoaded(true)
    if (!data.enabled || !data.items.length) {
      setMessage('NAS désactivé ou aucune racine autorisée.')
      return
    }
    setRoot(data.items[0])
    setPath('')
    await refresh(data.items[0], '')
    if (['admin', 'operator'].includes(identity.role)) await refreshReservations()
    setMessage(
      `Quota privé ${data.quota_bytes} octets ; fichier maximum ${data.upload_max_bytes} octets. La corbeille et les temporaires comptent dans le quota.`,
    )
  }
  const child = (name: string) => (path ? `${path}/${name}` : name)
  async function write(url: string, body: unknown) {
    await api(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
    await refresh()
  }
  async function refreshReservations() {
    setReservations((await (await api('/nas/uploads')).json()) as Reservation[])
  }
  async function upload(
    file: File,
    existing?: Transfer,
    destination?: { root: string; path: string },
  ) {
    if (file.size > 67108864)
      throw new Error(
        'Interface limitée à 64 Mio par fichier ; utiliser un client API pour davantage.',
      )
    let current = existing
    if (!current) {
      const response = await api('/nas/uploads', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ root, path: child(file.name), size: file.size }),
      })
      const state = (await response.json()) as { id: string; offset: number }
      current = { ...state, file }
      setTransfer(current)
    }
    const state = (await (await api(`/nas/uploads/${current.id}`)).json()) as { offset: number }
    current.offset = state.offset
    if (existing) {
      if (!globalThis.crypto?.subtle)
        throw new Error(
          'Reprise sûre indisponible : contexte HTTPS ou navigateur compatible requis.',
        )
      const prefix = await file.slice(0, current.offset).arrayBuffer()
      const hash = await crypto.subtle.digest('SHA-256', prefix)
      const sha256 = Array.from(new Uint8Array(hash), (byte) =>
        byte.toString(16).padStart(2, '0'),
      ).join('')
      await api(`/nas/uploads/${current.id}/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ offset: current.offset, sha256 }),
      })
    }
    while (current.offset < file.size) {
      const response = await api(`/nas/uploads/${current.id}?offset=${current.offset}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/octet-stream' },
        body: file.slice(current.offset, current.offset + 1048576),
      })
      const next = ((await response.json()) as { offset: number }).offset
      if (next <= current.offset) throw new Error('Aucune progression du transfert.')
      current.offset = next
      setTransfer({ ...current })
    }
    await api(`/nas/uploads/${current.id}/complete`, { method: 'POST' })
    setTransfer(null)
    await refreshReservations()
    await refresh(destination?.root ?? root, destination?.path ?? path)
    setMessage('Fichier reçu sans remplacement de fichier existant.')
  }
  async function download(name: string) {
    const response = await api(
      `/nas/download?root=${encodeURIComponent(root)}&path=${encodeURIComponent(child(name))}`,
    )
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = name
    anchor.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  async function showPreview(name: string) {
    setPreview(null)
    if (/\.(mp4|ogg|wav)$/i.test(name)) {
      const response = await api('/nas/media/grant', {
        method: 'POST',
        body: JSON.stringify({ root, path: child(name) }),
      })
      const grant = (await response.json()) as { url: string; type: string; expires_in: number }
      setPreview({ url: grant.url, type: grant.type, text: '' })
      setMessage(
        `Lecture HTTP Range ; autorisation limitée à ${grant.expires_in} secondes. Rouvrir l’aperçu après expiration.`,
      )
      return
    }
    const response = await api(
      `/nas/preview?root=${encodeURIComponent(root)}&path=${encodeURIComponent(child(name))}`,
    )
    const blob = await response.blob()
    const type = response.headers.get('content-type') ?? ''
    setPreview({
      url: URL.createObjectURL(blob),
      type,
      text: type.startsWith('text/plain') ? await blob.text() : '',
    })
  }
  return (
    <section
      className="space-y-3 rounded-xl border border-neutral-800 p-5"
      aria-label="Fichiers NAS privés"
    >
      <h2 className="text-xl font-semibold">Fichiers NAS privés</h2>
      <p>
        Chaque compte possède un espace séparé. Aucune donnée du téléphone n’est exposée
        automatiquement. Les fonctionnalités NAS non terminées restent indiquées dans le suivi.
      </p>
      <button disabled={busy || !!transfer} onClick={() => void perform(open)}>
        Ouvrir mon espace NAS
      </button>
      <p role="status">{message}</p>
      {preview && (
        <div aria-label="Aperçu privé">
          <button onClick={() => setPreview(null)}>Fermer l’aperçu</button>
          {preview.type.startsWith('text/plain') ? (
            <pre className="overflow-auto whitespace-pre-wrap">{preview.text}</pre>
          ) : preview.type.startsWith('image/') ? (
            <img src={preview.url} alt="Aperçu du fichier privé" />
          ) : preview.type.startsWith('audio/') ? (
            <audio controls src={preview.url} />
          ) : preview.type.startsWith('video/') ? (
            <video controls src={preview.url} />
          ) : (
            <iframe title="Aperçu PDF privé" sandbox="" src={preview.url} />
          )}
        </div>
      )}
      {loaded && !!roots.length && (
        <>
          <label>
            Racine NAS{' '}
            <select
              disabled={busy || !!transfer}
              value={root}
              onChange={(event) => {
                const selected = event.target.value
                setRoot(selected)
                setItems([])
                void perform(() => refresh(selected, ''))
              }}
            >
              {roots.map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
          </label>
          <p>Dossier : /{path}</p>
          <button
            disabled={busy || !!transfer || !path}
            onClick={() =>
              void perform(() => refresh(root, path.split('/').slice(0, -1).join('/')))
            }
          >
            Dossier parent
          </button>
          <button disabled={busy} onClick={() => void perform(() => refresh())}>
            Actualiser les fichiers
          </button>
          {canWrite && (
            <>
              <form
                onSubmit={(event) => {
                  event.preventDefault()
                  void perform(() => write('/nas/folders', { root, path: child(folder) }))
                }}
              >
                <label>
                  Nouveau dossier{' '}
                  <input
                    required
                    disabled={busy || !!transfer}
                    value={folder}
                    onChange={(event) => setFolder(event.target.value)}
                  />
                </label>
                <button disabled={busy || !!transfer}>Créer le dossier</button>
              </form>
              <label>
                Envoyer des fichiers{' '}
                <input
                  type="file"
                  multiple
                  disabled={busy || !!transfer}
                  onChange={(event) => {
                    const files = Array.from(event.target.files ?? [])
                    void perform(async () => {
                      for (const file of files) await upload(file)
                    })
                    event.target.value = ''
                  }}
                />
              </label>
              {transfer && (
                <div>
                  <p>
                    Transfert : {transfer.file.name} — {transfer.offset}/{transfer.file.size}{' '}
                    octets. Réservation persistante 24 h ; après reconnexion, sélectionner le même
                    fichier dans les transferts réservés.
                  </p>
                  <button
                    disabled={busy}
                    onClick={() => void perform(() => upload(transfer.file, transfer))}
                  >
                    Reprendre le transfert
                  </button>
                  <button
                    disabled={busy}
                    onClick={() =>
                      void perform(async () => {
                        await api(`/nas/uploads/${transfer.id}`, { method: 'DELETE' })
                        setTransfer(null)
                        setMessage('Transfert annulé.')
                      })
                    }
                  >
                    Annuler le transfert
                  </button>
                </div>
              )}
            </>
          )}
          {canWrite && (
            <div>
              <h3>Transferts réservés</h3>
              <button disabled={busy} onClick={() => void perform(refreshReservations)}>
                Relire les réservations
              </button>
              <ul>
                {reservations.map((row) => (
                  <li key={row.id}>
                    {row.root}/{row.path} — {row.offset}/{row.size} octets — {row.status} —
                    expiration {row.expires_at}
                    {row.status === 'active' && (
                      <label>
                        Reprendre {row.path}
                        <input
                          type="file"
                          disabled={busy || !!transfer}
                          onChange={(event) => {
                            const file = event.target.files?.[0]
                            event.target.value = ''
                            if (!file) return
                            if (file.size !== row.size) {
                              setMessage('Taille différente du transfert réservé.')
                              return
                            }
                            void perform(async () => {
                              setRoot(row.root)
                              setPath(row.path.split('/').slice(0, -1).join('/'))
                              await upload(
                                file,
                                { id: row.id, offset: row.offset, file },
                                {
                                  root: row.root,
                                  path: row.path.split('/').slice(0, -1).join('/'),
                                },
                              )
                            })
                          }}
                        />
                      </label>
                    )}
                    {['creating', 'publishing', 'cancelling'].includes(row.status) && (
                      <button
                        disabled={busy}
                        onClick={() => {
                          if (
                            window.confirm(
                              'Inspecter les identités et réconcilier cette intention interrompue ? Aucun déplacement ni suppression ne sera rejoué.',
                            )
                          )
                            void perform(async () => {
                              await api(`/nas/uploads/${row.id}/reconcile`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ confirm: true }),
                              })
                              await refreshReservations()
                              await refresh()
                            })
                        }}
                      >
                        Réconcilier {row.path}
                      </button>
                    )}
                    {['active', 'creating'].includes(row.status) && (
                      <button
                        disabled={busy}
                        onClick={() => {
                          if (
                            window.confirm(
                              'Annuler cette réservation et supprimer son temporaire identifié ?',
                            )
                          )
                            void perform(async () => {
                              await api(`/nas/uploads/${row.id}`, { method: 'DELETE' })
                              if (transfer?.id === row.id) setTransfer(null)
                              await refreshReservations()
                            })
                        }}
                      >
                        Annuler réservation {row.path}
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
          <ul>
            {items.map((item) => (
              <li key={item.name}>
                {item.name} — {item.kind === 'directory' ? 'dossier' : `${item.bytes} octets`}
                {item.kind === 'directory' ? (
                  <button
                    disabled={busy || !!transfer}
                    onClick={() => void perform(() => refresh(root, child(item.name)))}
                  >
                    Ouvrir {item.name}
                  </button>
                ) : (
                  <>
                    <button
                      disabled={busy || (item.bytes ?? 0) > 67108864}
                      onClick={() => void perform(() => download(item.name))}
                    >
                      Télécharger {item.name}
                    </button>
                    <button
                      disabled={busy}
                      onClick={() => void perform(() => showPreview(item.name))}
                    >
                      Aperçu {item.name}
                    </button>
                  </>
                )}
                {canWrite && (
                  <>
                    <button
                      disabled={busy || !!transfer}
                      onClick={() => {
                        const destination = window.prompt(
                          'Nouveau chemin relatif à votre espace (aucun remplacement) :',
                          child(item.name),
                        )
                        if (destination)
                          void perform(() =>
                            write('/nas/move', { root, path: child(item.name), destination }),
                          )
                      }}
                    >
                      Renommer/déplacer {item.name}
                    </button>
                    <button
                      disabled={busy}
                      onClick={() => {
                        if (
                          window.confirm(
                            `Mettre ${item.name} à la corbeille ? La purge après rétention est définitive.`,
                          )
                        )
                          void perform(() => write('/nas/trash', { root, path: child(item.name) }))
                      }}
                    >
                      Corbeille {item.name}
                    </button>
                  </>
                )}
              </li>
            ))}
          </ul>
          <button
            disabled={busy}
            onClick={() =>
              void perform(async () => {
                setStorage(null)
                setStorage(
                  await (await api(`/nas/storage?root=${encodeURIComponent(root)}`)).json(),
                )
              })
            }
          >
            Vérifier le stockage configuré
          </button>
          {storage && (
            <p>
              Stockage : {storage.free_bytes}/{storage.total_bytes} octets libres. USB :{' '}
              {storage.usb === true ? 'détecté' : 'non vérifiable'}. Aucun montage automatique.
            </p>
          )}
          {canWrite && (
            <button
              disabled={busy}
              onClick={() =>
                void perform(async () => {
                  setDuplicates([])
                  const result = (await (
                    await api(`/nas/duplicates?root=${encodeURIComponent(root)}`)
                  ).json()) as { groups: { bytes: number; paths: string[] }[] }
                  setDuplicates(result.groups)
                  setMessage(
                    'Recherche SHA-256 terminée dans les limites documentées ; aucune suppression.',
                  )
                })
              }
            >
              Chercher les doublons privés
            </button>
          )}
          <ul>
            {duplicates.map((group) => (
              <li key={group.paths.join('|')}>
                {group.bytes} octets : {group.paths.join(', ')}
              </li>
            ))}
          </ul>
          <h3>Corbeille privée</h3>
          <ul>
            {trash.map((item) => (
              <li key={item.id}>
                {item.root}/{item.path} — {item.status}
                {canWrite &&
                  ['pending', 'restoring', 'purging', 'unknown'].includes(item.status) && (
                    <button
                      disabled={busy}
                      onClick={() => {
                        if (
                          !window.confirm(
                            'Inspecter les identités enregistrées sans rejouer déplacement ou suppression ? Une ancienne entrée sans empreinte exige une inspection manuelle.',
                          )
                        )
                          return
                        void perform(async () => {
                          await api(`/nas/trash/${item.id}/reconcile`, {
                            method: 'POST',
                            body: JSON.stringify({ confirm: true }),
                          })
                          await refresh()
                        })
                      }}
                    >
                      Inspecter {item.path}
                    </button>
                  )}
                {canWrite && item.status === 'trashed' && (
                  <button
                    disabled={busy}
                    onClick={() =>
                      void perform(async () => {
                        await api(`/nas/trash/${item.id}/restore`, { method: 'POST' })
                        await refresh()
                      })
                    }
                  >
                    Restaurer {item.path}
                  </button>
                )}
              </li>
            ))}
          </ul>
          <p>
            La corbeille conserve les fichiers et dossiers bornés. Les résultats
            pending/restoring/purging après interruption demandent une inspection confirmée, jamais
            une répétition aveugle. Une purge commencée reste inconnue ; aucune adoption d’une
            ancienne entrée sans empreinte.
          </p>
        </>
      )}
    </section>
  )
}
