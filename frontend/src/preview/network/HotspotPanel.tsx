import PermissionButton from '../access/PermissionButton'
import Overlay from '../components/Overlay'
import { saveBlob } from '../pdf'
import { useHotspot, type HotspotTab, type Duration, type Profile } from './useHotspot'
const button =
  'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm hover:border-teal-400 disabled:opacity-40'
const input =
  'min-h-11 w-full min-w-0 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-base sm:text-sm'
export default function HotspotPanel({
  english,
  onEvent,
}: {
  english: boolean
  onEvent: (message: string) => void
}) {
  const model = useHotspot()
  return <HotspotWorkspace english={english} onEvent={onEvent} model={model} />
}
export function HotspotWorkspace({
  english,
  onEvent,
  model,
}: {
  english: boolean
  onEvent: (message: string) => void
  model: ReturnType<typeof useHotspot>
}) {
  const t = (fr: string, en: string) => (english ? en : fr)
  const {
    sessions,
    subscribers,
    vouchers,
    tab,
    switchTab,
    query,
    setQuery,
    status,
    setStatus,
    action,
    setAction,
    creating,
    setCreating,
    alias,
    setAlias,
    aliasError,
    profile,
    setProfile,
    duration,
    setDuration,
    create,
    confirm,
    filteredSessions,
    filteredVouchers,
    filteredSubscribers,
    profiles,
    durations,
  } = model
  const tabs: [HotspotTab, string][] = [
    ['sessions', t('Sessions', 'Sessions')],
    ['vouchers', t('Vouchers', 'Vouchers')],
    ['subscribers', t('Abonnés', 'Subscribers')],
  ]
  const label = (value: boolean) => (value ? t('Actif', 'Active') : t('Inactif', 'Inactive'))
  const empty =
    tab === 'sessions'
      ? !filteredSessions.length
      : tab === 'vouchers'
        ? !filteredVouchers.length
        : !filteredSubscribers.length
  function exportCsv() {
    const content = [
      'device,ip,subscriber,megabytes,active',
      ...sessions.map(
        (row) =>
          `${row.device},${row.ip},${subscribers.find((s) => s.id === row.subscriber)?.alias},${row.megabytes},${row.active}`,
      ),
    ].join('\n')
    saveBlob('phonenas-hotspot-demo.csv', new Blob([content], { type: 'text/csv' }))
    onEvent(t('Export hotspot fictif téléchargé', 'Synthetic hotspot export downloaded'))
  }
  return (
    <section
      aria-label={t('Gestion hotspot simulée', 'Simulated hotspot management')}
      className="space-y-5"
    >
      <div className="grid gap-3 sm:grid-cols-3">
        {[
          [t('Sessions actives', 'Active sessions'), sessions.filter((row) => row.active).length],
          [
            t('Abonnés actifs', 'Active subscribers'),
            subscribers.filter((row) => row.enabled).length,
          ],
          [
            t('Trafic fictif total', 'Total synthetic traffic'),
            `${sessions.reduce((sum, row) => sum + row.megabytes, 0)} ${t('Mo', 'MB')}`,
          ],
        ].map(([title, value]) => (
          <div key={title} className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <p className="text-xs text-slate-400">{title}</p>
            <p className="mt-3 text-2xl text-teal-300">{value}</p>
          </div>
        ))}
      </div>
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-3 sm:p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2>{t('Hotspot · bac à sable', 'Hotspot · sandbox')}</h2>
          <button className={button} onClick={exportCsv}>
            {t('Exporter les sessions CSV', 'Export sessions CSV')}
          </button>
        </div>
        <p className="mb-4 text-xs text-amber-200">
          {t(
            'Aucune connexion MikroTik. Les codes DEMO ne donnent aucun accès réseau. Ne saisir aucune donnée personnelle.',
            'No MikroTik connection. DEMO codes grant no network access. Never enter personal data.',
          )}
        </p>
        <div
          role="tablist"
          aria-label={t('Vues hotspot', 'Hotspot views')}
          className="flex gap-1 overflow-x-auto border-b border-slate-800 pb-2"
        >
          {tabs.map(([key, title], index) => (
            <button
              key={key}
              role="tab"
              id={`hotspot-tab-${key}`}
              aria-controls={`hotspot-panel-${key}`}
              aria-selected={tab === key}
              tabIndex={tab === key ? 0 : -1}
              className={`${button} shrink-0 ${tab === key ? 'border-teal-500 text-teal-300' : ''}`}
              onClick={() => switchTab(key)}
              onKeyDown={(event) => {
                let next = index
                if (event.key === 'ArrowRight') next = (index + 1) % tabs.length
                else if (event.key === 'ArrowLeft') next = (index + tabs.length - 1) % tabs.length
                else if (event.key === 'Home') next = 0
                else if (event.key === 'End') next = tabs.length - 1
                else return
                event.preventDefault()
                switchTab(tabs[next][0])
                document.getElementById(`hotspot-tab-${tabs[next][0]}`)?.focus()
              }}
            >
              {title}
            </button>
          ))}
        </div>
        <div className="my-4 flex flex-wrap gap-2">
          <input
            type="search"
            aria-label={t('Rechercher dans le hotspot', 'Search hotspot')}
            className={`${input} flex-1 basis-full sm:basis-auto`}
            placeholder={t('Rechercher un exemple…', 'Search samples…')}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
          <select
            aria-label={t('Filtrer les états', 'Filter status')}
            className={`${input} flex-1 sm:w-auto sm:flex-none`}
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option value="all">{t('Tous les états', 'All statuses')}</option>
            <option value="active">{t('Actifs', 'Active')}</option>
            <option value="inactive">{t('Inactifs', 'Inactive')}</option>
          </select>
          {tab !== 'sessions' && (
            <PermissionButton
              action="network.manage"
              className={button}
              disabled={tab === 'vouchers' ? vouchers.length >= 20 : subscribers.length >= 20}
              onClick={() => {
                setAlias('')
                setCreating(tab === 'vouchers' ? 'voucher' : 'subscriber')
              }}
            >
              {tab === 'vouchers'
                ? t('Créer un voucher fictif', 'Create sample voucher')
                : t('Ajouter un abonné fictif', 'Add sample subscriber')}
            </PermissionButton>
          )}
        </div>
        <div
          role="tabpanel"
          id={`hotspot-panel-${tab}`}
          aria-labelledby={`hotspot-tab-${tab}`}
          tabIndex={0}
          className="space-y-3"
        >
          {empty && (
            <p className="rounded-lg border border-dashed border-slate-700 px-3 py-8 text-center text-sm text-slate-500">
              {t(
                'Aucun exemple correspondant. Modifiez les filtres.',
                'No matching samples. Change the filters.',
              )}
            </p>
          )}
          {tab === 'sessions' &&
            filteredSessions.map((row) => (
              <article
                key={row.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 p-4"
              >
                <div className="min-w-0">
                  <h3 className="break-all text-sm font-medium">{row.device}</h3>
                  <p className="mt-2 text-xs text-slate-400">
                    {row.ip} · {subscribers.find((s) => s.id === row.subscriber)?.alias}
                  </p>
                  <p className="mt-2 text-xs text-slate-500">
                    {row.megabytes} {t('Mo', 'MB')} · {label(row.active)}
                  </p>
                </div>
                <PermissionButton
                  action="network.manage"
                  className={button}
                  disabled={!row.active}
                  aria-label={`${t('Déconnecter', 'Disconnect')} ${row.device}`}
                  onClick={() => setAction({ kind: 'disconnect', id: row.id })}
                >
                  {t('Déconnecter', 'Disconnect')}
                </PermissionButton>
              </article>
            ))}
          {tab === 'vouchers' &&
            filteredVouchers.map((row) => (
              <article
                key={row.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 p-4"
              >
                <div>
                  <h3 className="font-mono text-sm text-teal-300">{row.code}</h3>
                  <p className="mt-2 text-xs text-slate-400">
                    {row.duration === '7d' ? t('7j', '7d') : row.duration} · {row.profile} Mb/s ·{' '}
                    {row.revoked
                      ? t('Révoqué', 'Revoked')
                      : t('Disponible · fictif', 'Available · synthetic')}
                  </p>
                </div>
                <PermissionButton
                  action="network.manage"
                  className={button}
                  disabled={row.revoked}
                  aria-label={`${t('Révoquer', 'Revoke')} ${row.code}`}
                  onClick={() => setAction({ kind: 'revoke', id: row.id })}
                >
                  {t('Révoquer', 'Revoke')}
                </PermissionButton>
              </article>
            ))}
          {tab === 'subscribers' &&
            filteredSubscribers.map((row) => (
              <article
                key={row.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 p-4"
              >
                <div>
                  <h3 className="text-sm">{row.alias}</h3>
                  <p className="mt-2 text-xs text-slate-400">
                    {label(row.enabled)} ·{' '}
                    {sessions.filter((s) => s.active && s.subscriber === row.id).length}{' '}
                    {t('session(s)', 'session(s)')}
                  </p>
                </div>
                <PermissionButton
                  action="network.manage"
                  className={button}
                  aria-label={`${row.enabled ? t('Désactiver', 'Disable') : t('Activer', 'Enable')} ${row.alias}`}
                  onClick={() => setAction({ kind: 'subscriber', id: row.id })}
                >
                  {row.enabled ? t('Désactiver', 'Disable') : t('Activer', 'Enable')}
                </PermissionButton>
              </article>
            ))}
        </div>
        <p className="mt-4 text-xs text-slate-500">
          {t(
            'Maximum 20 vouchers et 20 abonnés. Validité configurée à titre illustratif, sans expiration automatique. Recharger réinitialise tout.',
            'Maximum 20 vouchers and 20 subscribers. Validity is illustrative, with no automatic expiry. Reload resets all data.',
          )}
        </p>
      </div>
      {action && (
        <Overlay
          title={t('Confirmer l’action simulée', 'Confirm simulated action')}
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          titleId="hotspot-action-title"
          onClose={() => setAction(null)}
        >
          <p className="text-sm text-slate-300">
            {action.kind === 'subscriber'
              ? t(
                  'Modifier cet abonné fictif ? Sa désactivation déconnecte aussi ses sessions simulées. Le réactiver ne reconnecte pas ses appareils.',
                  'Change this synthetic subscriber? Disabling also disconnects their simulated sessions. Enabling does not reconnect devices.',
                )
              : action.kind === 'revoke'
                ? t(
                    'Révoquer ce voucher de démonstration ? Aucun accès réel ne sera modifié.',
                    'Revoke this demo voucher? No actual access will be changed.',
                  )
                : t(
                    'Déconnecter cette session de démonstration ? Aucun appareil réel ne sera affecté.',
                    'Disconnect this demo session? No actual device will be affected.',
                  )}
          </p>
          <div className="mt-5 flex flex-wrap justify-end gap-2">
            <button className={button} onClick={() => setAction(null)}>
              {t('Annuler', 'Cancel')}
            </button>
            <PermissionButton
              action="network.manage"
              className={button}
              onClick={() => {
                if (confirm())
                  onEvent(t('Action hotspot fictive appliquée', 'Synthetic hotspot action applied'))
              }}
            >
              {t('Confirmer la simulation', 'Confirm simulation')}
            </PermissionButton>
          </div>
        </Overlay>
      )}
      {creating && (
        <Overlay
          title={
            creating === 'voucher'
              ? t('Nouveau voucher fictif', 'New sample voucher')
              : t('Nouvel abonné fictif', 'New sample subscriber')
          }
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          titleId="hotspot-create-title"
          onClose={() => setCreating(null)}
        >
          <div className="space-y-4">
            {creating === 'voucher' ? (
              <>
                <label className="block text-sm">
                  {t('Durée illustrative', 'Illustrative duration')}
                  <select
                    className={`${input} mt-2`}
                    value={duration}
                    onChange={(event) => setDuration(event.target.value as Duration)}
                  >
                    {durations.map((value) => (
                      <option key={value} value={value}>
                        {value === '7d'
                          ? t('7 jours', '7 days')
                          : value === '24h'
                            ? t('24 heures', '24 hours')
                            : t('1 heure', '1 hour')}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="block text-sm">
                  {t('Profil débit fictif', 'Synthetic bandwidth profile')}
                  <select
                    className={`${input} mt-2`}
                    value={profile}
                    onChange={(event) => setProfile(event.target.value as Profile)}
                  >
                    {profiles.map((value) => (
                      <option key={value} value={value}>
                        {value} Mb/s
                      </option>
                    ))}
                  </select>
                </label>
                <p className="text-xs text-amber-200">
                  {t(
                    'Code synthétique déterministe, pas un identifiant sécurisé ni une autorisation réelle.',
                    'Deterministic synthetic code, not a secure credential or actual authorization.',
                  )}
                </p>
              </>
            ) : (
              <label className="block text-sm">
                {t('Alias fictif (préfixe demo-)', 'Synthetic alias (demo- prefix)')}
                <input
                  autoComplete="off"
                  maxLength={25}
                  className={`${input} mt-2`}
                  value={alias}
                  placeholder="demo-guest"
                  onChange={(event) => setAlias(event.target.value.toLowerCase())}
                />
                <span className="mt-2 block text-xs text-slate-500">
                  {t(
                    'Alias unique : demo- puis 2 à 20 lettres/chiffres/tirets. Pas de nom ou d’e-mail personnel.',
                    'Unique alias: demo- then 2–20 letters/digits/hyphens. No personal name or email.',
                  )}
                </span>
              </label>
            )}
            <div className="flex flex-wrap justify-end gap-2">
              <button className={button} onClick={() => setCreating(null)}>
                {t('Annuler', 'Cancel')}
              </button>
              <PermissionButton
                action="network.manage"
                className={button}
                disabled={creating === 'subscriber' ? aliasError : vouchers.length >= 20}
                onClick={() => {
                  if (create())
                    onEvent(
                      t('Exemple hotspot créé en mémoire', 'Hotspot sample created in memory'),
                    )
                }}
              >
                {t('Créer l’exemple', 'Create sample')}
              </PermissionButton>
            </div>
          </div>
        </Overlay>
      )}
    </section>
  )
}
