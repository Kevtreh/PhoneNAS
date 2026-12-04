/** Transport synthétique : ne capture ni n'appelle jamais le fetch réseau original. */
export function installPreviewTransport() {
  globalThis.fetch = async (input, init) => {
    const value =
      typeof input === 'string' ? input : input instanceof URL ? input.pathname : input.url
    const path = value.split('?')[0]
    if (init?.method && init.method !== 'GET') return new Response('{}', { status: 403 })
    const json = (data: unknown) =>
      new Response(JSON.stringify(data), { headers: { 'Content-Type': 'application/json' } })
    switch (path) {
      case '/api/v1/auth/me':
        return json({ role: 'reader' })
      case '/api/v1/nas/roots':
        return json({
          enabled: true,
          items: ['demonstration'],
          quota_bytes: 1073741824,
          upload_max_bytes: 67108864,
        })
      case '/api/v1/nas/entries':
        return json({ items: [{ name: 'Bienvenue.txt', kind: 'file', bytes: 62 }] })
      case '/api/v1/nas/trash':
        return json([])
      case '/api/v1/nas/preview':
        return new Response(
          'Données fictives PhoneNAS. Aucun NAS réel ni cloud de données connecté.',
          { headers: { 'Content-Type': 'text/plain' } },
        )
      case '/api/v1/nas/download':
        return new Response('Fichier fictif PhoneNAS, sans données privées.')
      case '/api/v1/nas/storage':
        return json({ free_bytes: 805306368, total_bytes: 1073741824, usb: null })
      default:
        return new Response('{}', { status: 404 })
    }
  }
}
