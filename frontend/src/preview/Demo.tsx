import { useEffect, useState } from 'react'
import {
  Activity,
  Bell,
  Folder,
  HardDrive,
  LayoutDashboard,
  Network,
  Settings,
  Shield,
  Smartphone,
} from 'lucide-react'

const sections = [
  'Vue d’ensemble',
  'Monitoring',
  'Services',
  'Fichiers',
  'Alertes',
  'Sécurité',
  'Réseau',
  'Maintenance',
] as const
type Section = (typeof sections)[number]
const icons = [LayoutDashboard, Activity, Settings, Folder, Bell, Shield, Network, HardDrive]
const initialFiles = [
  { name: 'Documents', size: '12 fichiers', folder: true },
  { name: 'Photos', size: '248 fichiers', folder: true },
  { name: 'Rapport-hebdomadaire.txt', size: '2 Ko', folder: false },
  { name: 'Bienvenue.txt', size: '1 Ko', folder: false },
]
const graph = Array.from(
  { length: 48 },
  (_, i) => 23 + Math.sin(i * 0.65) * 13 + Math.cos(i * 1.7) * 7,
)

export default function Demo() {
  const [section, setSection] = useState<Section>('Vue d’ensemble')
  const [english, setEnglish] = useState(false)
  const [notice, setNotice] = useState('')
  const [tick, setTick] = useState(0)
  const [services, setServices] = useState([
    { name: 'phonenas-api', running: true },
    { name: 'nginx', running: true },
    { name: 'rsync-backup', running: false },
  ])
  const [files, setFiles] = useState(initialFiles)
  const [trash, setTrash] = useState<typeof initialFiles>([])
  const [search, setSearch] = useState('')
  const [folder, setFolder] = useState('')
  const [alerts, setAlerts] = useState([
    {
      title: 'Température batterie élevée',
      detail: '41,2 °C · seuil 40 °C · il y a 12 min',
      acknowledged: false,
    },
    {
      title: 'Sauvegarde terminée',
      detail: 'Configuration + SQLite · il y a 2 h',
      acknowledged: false,
    },
  ])
  const [extraPort, setExtraPort] = useState(false)
  const [totp, setTotp] = useState(true)
  const [sessionActive, setSessionActive] = useState(true)
  const [backups, setBackups] = useState(3)
  const [maintenance, setMaintenance] = useState(false)
  const [profile, setProfile] = useState('Équilibré')
  const [period, setPeriod] = useState('24 h')
  const [online, setOnline] = useState(navigator.onLine)
  const [events, setEvents] = useState([
    'Connexion à la démonstration',
    'Sauvegarde simulée vérifiée',
  ])
  const t = (fr: string, en: string) => (english ? en : fr)
  function act(message: string) {
    setNotice(message)
    setEvents((previous) => [message, ...previous].slice(0, 12))
  }
  useEffect(() => {
    const timer = window.setInterval(() => setTick((value) => value + 1), 5000)
    const update = () => setOnline(navigator.onLine)
    window.addEventListener('online', update)
    window.addEventListener('offline', update)
    return () => {
      window.clearInterval(timer)
      window.removeEventListener('online', update)
      window.removeEventListener('offline', update)
    }
  }, [])
  function download(name: string, content: string, type = 'text/plain') {
    const url = URL.createObjectURL(new Blob([content], { type }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = name
    anchor.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    act(t('Export fictif téléchargé', 'Synthetic export downloaded'))
  }
  const labels = english
    ? [
        'Overview',
        'Monitoring',
        'Services',
        'Files',
        'Alerts',
        'Security',
        'Network',
        'Maintenance',
      ]
    : sections
  const card = 'rounded-2xl border border-slate-800 bg-slate-900/70 p-5'
  const button =
    'rounded-lg border border-slate-700 px-3 py-2 text-sm hover:border-teal-400 hover:bg-slate-800 disabled:opacity-40'
  const cpu = Math.round(graph[tick % graph.length])
  return (
    <div className="min-h-screen bg-[#090e19] text-slate-200">
      <div className="border-b border-amber-700/40 bg-amber-950/40 px-5 py-2 text-center text-xs text-amber-200">
        {t(
          'DÉMONSTRATION · Données fictives · Aucune action sur votre téléphone ou routeur · Ne saisir aucun secret',
          'DEMO · Synthetic data · No phone or router connected · Never enter secrets',
        )}
      </div>
      <div className="mx-auto flex max-w-[1600px] flex-col md:flex-row">
        <aside className="border-b border-slate-800 p-5 md:min-h-screen md:w-60 md:shrink-0 md:border-b-0 md:border-r">
          <a href="/" className="mb-8 flex items-center gap-3 text-xl font-bold tracking-tight">
            <span className="rounded-xl bg-teal-400/15 p-2 text-teal-300">
              <Smartphone size={24} />
            </span>
            PhoneNAS<span className="text-xs font-normal text-teal-400">DEMO</span>
          </a>
          <p className="mb-3 text-xs uppercase tracking-widest text-slate-500">
            {t('Espace de gestion', 'Workspace')}
          </p>
          <nav
            aria-label={t('Navigation principale', 'Main navigation')}
            className="flex flex-wrap gap-1 md:flex-col"
          >
            {sections.map((name, i) => {
              const Icon = icons[i]
              return (
                <button
                  key={name}
                  aria-current={section === name ? 'page' : undefined}
                  onClick={() => {
                    setSection(name)
                    setNotice('')
                  }}
                  className={`flex items-center gap-3 rounded-xl px-3 py-3 text-left text-sm ${section === name ? 'bg-teal-400/10 text-teal-300' : 'text-slate-400 hover:bg-slate-800 hover:text-white'}`}
                >
                  <Icon size={18} />
                  {labels[i]}
                </button>
              )
            })}
          </nav>
          <div className="mt-10 rounded-xl border border-slate-800 p-4 text-xs text-slate-400">
            <div className="mb-2 flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-teal-400" />
              Pixel · {t('simulé', 'simulated')}
            </div>
            Android 14 · Termux
            <br />
            {t('Aucune connexion réelle', 'No live connection')}
          </div>
        </aside>
        <main className="min-w-0 flex-1 space-y-6 p-5 md:p-9">
          <header className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <p className="mb-1 text-xs text-slate-500">
                PhoneNAS / {labels[sections.indexOf(section)]}
              </p>
              <h1 className="text-2xl font-semibold tracking-tight md:text-3xl">
                {labels[sections.indexOf(section)]}
              </h1>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-xs text-slate-400">
                {online ? t('Démo locale active', 'Local demo active') : t('Hors ligne', 'Offline')}
              </span>
              <button
                className={button}
                onClick={() => setEnglish(!english)}
                aria-label="Change language"
              >
                {english ? 'FR' : 'EN'}
              </button>
              <span className="rounded-full bg-slate-800 px-3 py-2 text-xs">AD · Demo</span>
            </div>
          </header>
          {notice && (
            <div
              role="status"
              className="flex items-center justify-between rounded-xl border border-teal-700 bg-teal-950/40 p-4 text-sm text-teal-200"
            >
              {notice}
              <button aria-label={t('Fermer', 'Close')} onClick={() => setNotice('')}>
                ✕
              </button>
            </div>
          )}
          {(section === 'Vue d’ensemble' || section === 'Monitoring') && (
            <>
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {[
                  [t('Processeur', 'CPU'), `${cpu} %`, '8 cœurs · 1,8 GHz', cpu],
                  [t('Mémoire', 'Memory'), '2,4 / 8 Go', t('30 % utilisés', '30% used'), 30],
                  [
                    t('Stockage', 'Storage'),
                    '84 / 128 Go',
                    t('44 Go disponibles', '44 GB available'),
                    66,
                  ],
                  [t('Batterie', 'Battery'), '82 %', '36,4 °C · USB-C', 82],
                ].map(([title, value, detail, progress]) => (
                  <div className={card} key={title}>
                    <p className="text-sm text-slate-400">{title}</p>
                    <p className="mt-4 text-2xl font-semibold text-white">{value}</p>
                    <div className="my-4 h-1.5 rounded-full bg-slate-800">
                      <svg viewBox="0 0 100 4" className="h-full w-full" aria-hidden="true">
                        <rect width={Number(progress)} height="4" rx="2" fill="#2dd4bf" />
                      </svg>
                    </div>
                    <p className="text-xs text-slate-500">{detail}</p>
                  </div>
                ))}
              </div>
              <div className="grid gap-5 xl:grid-cols-3">
                <section className={`${card} xl:col-span-2`}>
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <h2 className="font-medium">{t('Activité système', 'System activity')}</h2>
                    <div className="flex gap-1">
                      {['1 h', '24 h', '7 j', '30 j'].map((value) => (
                        <button
                          className={`${button} ${period === value ? 'text-teal-300' : ''}`}
                          key={value}
                          onClick={() => setPeriod(value)}
                        >
                          {value}
                        </button>
                      ))}
                    </div>
                  </div>
                  <p className="mt-2 text-xs text-slate-500">
                    CPU · {period} · {t('historique synthétique', 'synthetic history')}
                  </p>
                  <svg
                    viewBox="0 0 600 180"
                    role="img"
                    aria-label={t('Courbe CPU simulée', 'Simulated CPU chart')}
                    className="my-6 w-full"
                  >
                    <defs>
                      <linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#2dd4bf" stopOpacity=".3" />
                        <stop offset="100%" stopColor="#2dd4bf" stopOpacity="0" />
                      </linearGradient>
                    </defs>
                    {[30, 80, 130, 175].map((y) => (
                      <line key={y} x1="0" y1={y} x2="600" y2={y} stroke="#1e293b" />
                    ))}
                    <path
                      d={`M0,180 ${graph.map((v, i) => `L${(i * 600) / 47},${170 - v * (period === '1 h' ? 2 : 2.6)}`).join(' ')} L600,180Z`}
                      fill="url(#area)"
                    />
                    <polyline
                      points={graph
                        .map(
                          (v, i) => `${(i * 600) / 47},${170 - v * (period === '1 h' ? 2 : 2.6)}`,
                        )
                        .join(' ')}
                      fill="none"
                      stroke="#2dd4bf"
                      strokeWidth="2.5"
                    />
                  </svg>
                  <button
                    className={button}
                    onClick={() =>
                      download(
                        'metriques-demo.csv',
                        'index,cpu_percent\n' +
                          graph.map((v, i) => `${i},${v.toFixed(1)}`).join('\n'),
                        'text/csv',
                      )
                    }
                  >
                    {t('Exporter CSV', 'Export CSV')}
                  </button>
                </section>
                <section className={card}>
                  <h2>{t('Santé du système', 'System health')}</h2>
                  <div className="mx-auto my-7 flex h-36 w-36 flex-col items-center justify-center rounded-full border-[9px] border-teal-400/70">
                    <strong className="text-4xl text-white">
                      94<span className="text-base text-slate-500">/100</span>
                    </strong>
                    <span className="mt-1 text-xs text-teal-300">
                      {t('Optimal · fictif', 'Optimal · synthetic')}
                    </span>
                  </div>
                  <p className="border-t border-slate-800 pt-4 text-sm text-slate-400">
                    ↑ 12,8 Mb/s ↓ 48,2 Mb/s
                  </p>
                  <p className="mt-3 text-xs text-slate-500">
                    {t(
                      'Disponibilité simulée : 3 j 14 h. Ce compteur ne prouve aucune stabilité réelle.',
                      'Simulated uptime: 3d 14h. This is not evidence of real stability.',
                    )}
                  </p>
                </section>
              </div>
              <section className={card}>
                <h2 className="mb-4">{t('Activité récente', 'Recent activity')}</h2>
                {events.slice(0, 5).map((event, i) => (
                  <p
                    key={`${event}-${i}`}
                    className="border-t border-slate-800 py-3 text-sm text-slate-400"
                  >
                    <span className="mr-3 text-teal-400">●</span>
                    {event}
                  </p>
                ))}
              </section>
            </>
          )}
          {section === 'Services' && (
            <section className={card}>
              <h2 className="mb-4">{t('Services simulés', 'Simulated services')}</h2>
              {services.map((service) => (
                <div
                  key={service.name}
                  className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-800 py-5"
                >
                  <div>
                    <strong>{service.name}</strong>
                    <p
                      className={`mt-1 text-xs ${service.running ? 'text-teal-300' : 'text-slate-500'}`}
                    >
                      {service.running ? t('En cours', 'Running') : t('Arrêté', 'Stopped')}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      className={button}
                      onClick={() => {
                        setServices((items) =>
                          items.map((item) =>
                            item.name === service.name ? { ...item, running: !item.running } : item,
                          ),
                        )
                        act(
                          t(
                            'État du service modifié en simulation',
                            'Service state changed in simulation',
                          ),
                        )
                      }}
                    >
                      {service.running ? t('Arrêter', 'Stop') : t('Démarrer', 'Start')}
                    </button>
                    <button
                      className={button}
                      disabled={!service.running}
                      onClick={() =>
                        act(t('Redémarrage simulé terminé', 'Simulated restart completed'))
                      }
                    >
                      {t('Redémarrer', 'Restart')}
                    </button>
                    <button
                      className={button}
                      onClick={() => act(`${service.name} · INFO · demo ready · 200 OK`)}
                    >
                      Logs
                    </button>
                  </div>
                </div>
              ))}
            </section>
          )}
          {section === 'Fichiers' && (
            <section className={card}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2>
                  {t('Stockage de démonstration', 'Demo storage')} / {folder}
                </h2>
                <input
                  aria-label={t('Rechercher un fichier', 'Search files')}
                  placeholder={t('Rechercher…', 'Search…')}
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
                />
              </div>
              <p className="my-4 text-xs text-amber-200">
                {t(
                  'Aucun fichier personnel téléversé. Les ajouts créent uniquement des exemples fictifs en mémoire.',
                  'No personal uploads. Adding creates only synthetic in-memory examples.',
                )}
              </p>
              <div className="mb-4 flex gap-2">
                <button
                  className={button}
                  onClick={() => {
                    setFiles((items) => [
                      ...items,
                      { name: `Exemple-${items.length}.txt`, size: '1 Ko', folder: false },
                    ])
                    act(t('Fichier fictif ajouté', 'Synthetic file added'))
                  }}
                >
                  {t('Ajouter un exemple', 'Add sample')}
                </button>
                {folder && (
                  <button className={button} onClick={() => setFolder('')}>
                    ← {t('Racine', 'Root')}
                  </button>
                )}
              </div>
              {files
                .filter(
                  (f) =>
                    f.name.toLowerCase().includes(search.toLowerCase()) && (!folder || !f.folder),
                )
                .map((file) => (
                  <div
                    key={file.name}
                    className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 py-4"
                  >
                    <button
                      className="flex items-center gap-3 text-sm"
                      onClick={() =>
                        file.folder
                          ? setFolder(file.name)
                          : act(
                              t(
                                'Aperçu : ceci est un document fictif PhoneNAS.',
                                'Preview: this is a synthetic PhoneNAS document.',
                              ),
                            )
                      }
                    >
                      <Folder size={18} className="text-teal-400" />
                      {file.name}
                      <span className="text-xs text-slate-500">{file.size}</span>
                    </button>
                    <div className="flex gap-2">
                      {!file.folder && (
                        <button
                          className={button}
                          onClick={() =>
                            download(file.name, 'PhoneNAS DEMO — synthetic file. No private data.')
                          }
                        >
                          {t('Télécharger', 'Download')}
                        </button>
                      )}
                      <button
                        className={button}
                        onClick={() =>
                          act(
                            t(
                              'Partage simulé créé pour 1 heure. Aucun lien public réel émis.',
                              'One-hour share simulated. No actual public link created.',
                            ),
                          )
                        }
                      >
                        {t('Partager', 'Share')}
                      </button>
                      <button
                        className={button}
                        onClick={() => {
                          setTrash((items) => [...items, file])
                          setFiles((items) => items.filter((item) => item.name !== file.name))
                          act(t('Déplacé dans la corbeille fictive', 'Moved to synthetic trash'))
                        }}
                      >
                        {t('Corbeille', 'Trash')}
                      </button>
                    </div>
                  </div>
                ))}
              <h3 className="mt-6 text-sm text-slate-400">
                {t('Corbeille', 'Trash')} ({trash.length})
              </h3>
              {trash.map((file) => (
                <div key={file.name} className="mt-3 flex items-center justify-between text-sm">
                  {file.name}
                  <button
                    className={button}
                    onClick={() => {
                      setFiles((items) => [...items, file])
                      setTrash((items) => items.filter((item) => item.name !== file.name))
                      act(t('Restauration fictive terminée', 'Synthetic restore completed'))
                    }}
                  >
                    {t('Restaurer', 'Restore')}
                  </button>
                </div>
              ))}
            </section>
          )}
          {section === 'Alertes' && (
            <section className={card}>
              <div className="mb-4 flex items-center justify-between">
                <h2>{t('Centre de notifications', 'Notification center')}</h2>
                <button
                  className={button}
                  onClick={() => {
                    setAlerts((items) => [
                      {
                        title: t('Alerte de test', 'Test alert'),
                        detail: t(
                          'Canaux Telegram / e-mail / ntfy / SMS simulés',
                          'Simulated Telegram / email / ntfy / SMS channels',
                        ),
                        acknowledged: false,
                      },
                      ...items,
                    ])
                    act(
                      t(
                        'Notification simulée, aucun message envoyé',
                        'Notification simulated, no message sent',
                      ),
                    )
                  }}
                >
                  {t('Tester une alerte', 'Test alert')}
                </button>
              </div>
              {alerts.map((alert, i) => (
                <div
                  key={i}
                  className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 py-5"
                >
                  <div>
                    <p>{alert.title}</p>
                    <p className="mt-1 text-xs text-slate-500">{alert.detail}</p>
                  </div>
                  <button
                    className={button}
                    disabled={alert.acknowledged}
                    onClick={() =>
                      setAlerts((items) =>
                        items.map((item, j) => (i === j ? { ...item, acknowledged: true } : item)),
                      )
                    }
                  >
                    {alert.acknowledged
                      ? t('Acquittée', 'Acknowledged')
                      : t('Acquitter', 'Acknowledge')}
                  </button>
                </div>
              ))}
            </section>
          )}
          {section === 'Sécurité' && (
            <div className="grid gap-5 lg:grid-cols-2">
              <section className={card}>
                <h2>{t('Exposition simulée', 'Simulated exposure')}</h2>
                <p className="my-4 text-sm text-slate-400">443 / HTTPS · 8022 / SSH · LAN</p>
                <p className={extraPort ? 'text-amber-300' : 'text-teal-300'}>
                  {extraPort
                    ? t('Écart détecté : port 8080 inattendu', 'Mismatch: unexpected port 8080')
                    : t('Ports conformes à la liste attendue', 'Ports match expected list')}
                </p>
                <button
                  className={`${button} mt-4`}
                  onClick={() => {
                    setExtraPort(!extraPort)
                    act(
                      t(
                        'Scénario exposition modifié, aucun scan réseau',
                        'Exposure scenario changed, no network scan',
                      ),
                    )
                  }}
                >
                  {t('Simuler / retirer un écart', 'Toggle mismatch scenario')}
                </button>
                <p className="mt-4 text-xs text-slate-500">
                  {t(
                    'Aucune preuve de pare-feu, TLS ou VPN réel.',
                    'No evidence of actual firewall, TLS or VPN.',
                  )}
                </p>
              </section>
              <section className={card}>
                <h2>{t('Authentification et sessions', 'Authentication & sessions')}</h2>
                <button
                  className={`${button} my-4`}
                  onClick={() => {
                    setTotp(!totp)
                    act(t('Politique 2FA fictive modifiée', 'Synthetic 2FA policy changed'))
                  }}
                >
                  2FA : {totp ? 'ON' : 'OFF'}
                </button>
                <div className="flex items-center justify-between gap-3 text-sm">
                  <span>Firefox · Demo {sessionActive ? '●' : '○'}</span>
                  <button
                    className={button}
                    disabled={!sessionActive}
                    onClick={() => {
                      setSessionActive(false)
                      act(t('Session fictive révoquée', 'Synthetic session revoked'))
                    }}
                  >
                    {t('Révoquer', 'Revoke')}
                  </button>
                </div>
              </section>
              <section className={card}>
                <h2>{t('Sauvegardes chiffrées', 'Encrypted backups')}</h2>
                <p className="my-4 text-sm text-slate-400">
                  {backups} snapshots · Restic · {t('simulés uniquement', 'simulated only')}
                </p>
                <div className="flex flex-wrap gap-2">
                  <button
                    className={button}
                    onClick={() => {
                      setBackups((value) => value + 1)
                      act(
                        t(
                          'Snapshot fictif créé, aucun chiffrement exécuté',
                          'Synthetic snapshot created, no encryption executed',
                        ),
                      )
                    }}
                  >
                    {t('Sauvegarder', 'Back up')}
                  </button>
                  <button
                    className={button}
                    onClick={() =>
                      act(
                        t(
                          'Recette de restauration simulée : empreintes et SQLite OK. Aucune base remplacée.',
                          'Simulated restore: checksums and SQLite OK. No database replaced.',
                        ),
                      )
                    }
                  >
                    {t('Tester la restauration', 'Test restore')}
                  </button>
                </div>
              </section>
              <section className={card}>
                <h2>{t('Journal d’audit fictif', 'Synthetic audit log')}</h2>
                {events.slice(0, 6).map((event, i) => (
                  <p key={i} className="mt-3 text-xs text-slate-400">
                    demo-admin · {event}
                  </p>
                ))}
              </section>
            </div>
          )}
          {section === 'Réseau' && (
            <>
              <div className="grid gap-4 sm:grid-cols-3">
                {[
                  ['Uplink', 'WAN · 98 Mb/s'],
                  [t('Clients DHCP', 'DHCP clients'), '12'],
                  ['Hotspot', t('8 sessions actives', '8 active sessions')],
                ].map(([label, value]) => (
                  <section key={label} className={card}>
                    <p className="text-sm text-slate-400">{label}</p>
                    <p className="mt-4 text-xl text-teal-300">{value}</p>
                  </section>
                ))}
              </div>
              <section className={card}>
                <h2 className="mb-4">MikroTik · {t('connecteur simulé', 'simulated connector')}</h2>
                <p className="mb-5 text-sm text-slate-500">
                  {t(
                    'Aucun compte routeur, aucune requête REST, aucune modification hotspot/DNS/NAT.',
                    'No router account, no REST request, no hotspot/DNS/NAT changes.',
                  )}
                </p>
                {[
                  'demo-laptop · 192.0.2.10 · Wi-Fi',
                  'demo-tablet · 192.0.2.11 · Wi-Fi',
                  'demo-tv · 192.0.2.12 · Ethernet',
                ].map((client) => (
                  <p key={client} className="border-t border-slate-800 py-4 text-sm">
                    {client}
                  </p>
                ))}
                <div className="mt-4 flex flex-wrap gap-2">
                  <button
                    className={button}
                    onClick={() =>
                      act(
                        t(
                          'Voucher fictif : DEMO-24H · aucun accès réel accordé',
                          'Synthetic voucher: DEMO-24H · no actual access granted',
                        ),
                      )
                    }
                  >
                    {t('Créer un voucher fictif', 'Create sample voucher')}
                  </button>
                  <button
                    className={button}
                    onClick={() =>
                      download(
                        'rapport-reseau-demo.txt',
                        'PhoneNAS — SYNTHETIC REPORT\n12 DHCP clients\n8 hotspot sessions\nNo real measurements.',
                      )
                    }
                  >
                    {t('Exporter le rapport fictif', 'Export synthetic report')}
                  </button>
                </div>
              </section>
            </>
          )}
          {section === 'Maintenance' && (
            <section className={card}>
              <h2>{t('Maintenance et optimisation', 'Maintenance & optimization')}</h2>
              <label className="my-5 flex flex-wrap items-center gap-4 text-sm">
                {t('Profil énergétique', 'Energy profile')}
                <select
                  className="rounded-lg border border-slate-700 bg-slate-950 p-2"
                  value={profile}
                  onChange={(e) => {
                    setProfile(e.target.value)
                    act(t('Profil simulé appliqué', 'Simulated profile applied'))
                  }}
                >
                  {['Performance', 'Équilibré', 'Éco'].map((p) => (
                    <option key={p}>{p}</option>
                  ))}
                </select>
              </label>
              <div className="flex flex-wrap gap-3">
                <button
                  className={button}
                  onClick={() => {
                    setMaintenance(!maintenance)
                    act(t('Mode maintenance fictif modifié', 'Synthetic maintenance mode changed'))
                  }}
                >
                  {t('Maintenance', 'Maintenance')} : {maintenance ? 'ON' : 'OFF'}
                </button>
                <button
                  className={button}
                  onClick={() =>
                    act(
                      t(
                        'Aperçu nettoyage : 124 Mo de caches fictifs. Aucune suppression.',
                        'Cleanup preview: 124 MB synthetic cache. Nothing deleted.',
                      ),
                    )
                  }
                >
                  {t('Aperçu nettoyage', 'Preview cleanup')}
                </button>
                <button
                  className={button}
                  onClick={() =>
                    act(
                      t(
                        'Optimisation SQLite simulée terminée',
                        'Simulated SQLite optimization completed',
                      ),
                    )
                  }
                >
                  {t('Optimiser la base', 'Optimize database')}
                </button>
                <button
                  className={button}
                  onClick={() =>
                    act(
                      t(
                        'Tâche fictive planifiée : sauvegarde quotidienne à 03:00',
                        'Synthetic task scheduled: daily backup at 03:00',
                      ),
                    )
                  }
                >
                  {t('Planifier une tâche', 'Schedule task')}
                </button>
              </div>
              <p className="mt-6 text-xs text-slate-500">
                {t(
                  'État conservé uniquement en mémoire. Recharger la page réinitialise la démonstration.',
                  'State is in memory only. Reload to reset the demonstration.',
                )}
              </p>
            </section>
          )}
          <footer className="border-t border-slate-800 pt-5 text-xs text-slate-500">
            PhoneNAS ·{' '}
            {t(
              'Démo interactive isolée — pas une instance de production',
              'Isolated interactive demo — not a production instance',
            )}{' '}
            · v0.2-demo
          </footer>
        </main>
      </div>
    </div>
  )
}
