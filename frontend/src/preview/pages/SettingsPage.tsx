import PermissionButton from '../access/PermissionButton'
import { useEffect, useRef, useState } from 'react'
import Overlay from '../components/Overlay'
import { saveBlob } from '../pdf'
import {
  channels,
  defaultConfig,
  exportDemoConfig,
  maxConfigBytes,
  parseDemoConfig,
  type DemoConfig,
} from '../settings/config'
import type { DemoState } from '../hooks/useDemoState'
const input =
  'mt-2 min-h-11 w-full min-w-0 rounded-lg border border-slate-700 bg-slate-950 p-2 text-base sm:text-sm'
export default function SettingsPage({ model }: { model: DemoState }) {
  const { section, config, applyConfig, t, act, card, button } = model
  const [pending, setPending] = useState<DemoConfig | null>(null)
  const [error, setError] = useState(false)
  const [busy, setBusy] = useState(false)
  const [confirmReset, setConfirmReset] = useState(false)
  const request = useRef(0)
  useEffect(
    () => () => {
      request.current++
    },
    [],
  )
  const change = (patch: Partial<DemoConfig>) => applyConfig({ ...config, ...patch })
  return (
    <div hidden={section !== 'Paramètres'} className="space-y-5">
      <section className={card}>
        <h2>{t('Préférences de démonstration', 'Demo preferences')}</h2>
        <p className="my-4 text-sm text-slate-400">
          {t(
            'État en mémoire uniquement. Recharger remet les paramètres par défaut. Aucun réglage du téléphone, du routeur ou du serveur réel.',
            'In-memory state only. Reload restores defaults. No actual phone, router or server settings are changed.',
          )}
        </p>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm">
            {t('Thème', 'Theme')}
            <select
              className={input}
              value={config.theme}
              onChange={(event) => change({ theme: event.target.value as DemoConfig['theme'] })}
            >
              <option value="dark">{t('Sombre', 'Dark')}</option>
              <option value="light">{t('Clair', 'Light')}</option>
            </select>
          </label>
          <label className="text-sm">
            {t('Langue', 'Language')}
            <select
              className={input}
              value={config.language}
              onChange={(event) =>
                change({ language: event.target.value as DemoConfig['language'] })
              }
            >
              <option value="fr">Français</option>
              <option value="en">English</option>
            </select>
          </label>
          <label className="text-sm">
            {t('Rafraîchissement du graphe fictif', 'Synthetic graph refresh')}
            <select
              className={input}
              disabled={!model.access.can('settings.configure')}
              value={config.intervalSeconds}
              onChange={(event) =>
                change({
                  intervalSeconds: Number(event.target.value) as DemoConfig['intervalSeconds'],
                })
              }
            >
              {[5, 10, 30, 60].map((value) => (
                <option key={value} value={value}>
                  {value} s
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            {t('Rétention illustrative des alertes', 'Illustrative alert retention')}
            <select
              className={input}
              disabled={!model.access.can('settings.configure')}
              value={config.retentionDays}
              onChange={(event) =>
                change({ retentionDays: Number(event.target.value) as DemoConfig['retentionDays'] })
              }
            >
              {[1, 7, 30].map((value) => (
                <option key={value} value={value}>
                  {value} {t('jour(s)', 'day(s)')}
                </option>
              ))}
            </select>
          </label>
        </div>
        <p className="mt-4 text-xs text-amber-200">
          {t(
            'Seul le rafraîchissement du graphe agit sur un timer local. La rétention est une préférence illustrative : aucune purge automatique, historique toujours borné à 50 alertes.',
            'Only graph refresh controls a local timer. Retention is an illustrative preference: no automatic purge, history still capped at 50 alerts.',
          )}
        </p>
        <fieldset className="mt-6">
          <legend className="text-sm">
            {t('Canaux fictifs préférés', 'Preferred synthetic channels')}
          </legend>
          <div className="mt-3 flex flex-wrap gap-4">
            {channels.map((channel) => (
              <label key={channel} className="flex min-h-11 items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  disabled={!model.access.can('settings.configure')}
                  checked={config.channels.includes(channel)}
                  onChange={(event) =>
                    change({
                      channels: event.target.checked
                        ? [...config.channels, channel]
                        : config.channels.filter((value) => value !== channel),
                    })
                  }
                />
                {channel === 'email'
                  ? 'E-mail'
                  : channel === 'sms'
                    ? 'SMS'
                    : channel === 'telegram'
                      ? 'Telegram'
                      : 'ntfy'}
              </label>
            ))}
          </div>
        </fieldset>
        <p className="text-xs text-slate-500">
          {t(
            'Préférences exportables seulement : aucun transport, aucun envoi et aucune adresse ou clé demandée. Les tests d’alertes restent simulés indépendamment de ces choix.',
            'Exportable preferences only: no transport, no sending and no address or key requested. Alert tests remain simulated regardless of these choices.',
          )}
        </p>
      </section>
      <section className={card}>
        <h2>{t('Configuration locale · JSON v1', 'Local configuration · JSON v1')}</h2>
        <p className="my-4 text-sm text-slate-400">
          {t(
            'Export limité aux six champs de préférences. Ne contient ni fichier, ni alerte, ni compte, ni secret. Import maximum 4 Kio ; clés inconnues et valeurs hors liste refusées.',
            'Export limited to six preference fields. Contains no file, alert, account or secret. Maximum import 4 KiB; unknown keys and values outside allowlists are rejected.',
          )}
        </p>
        <div className="flex flex-wrap gap-3">
          <button
            className={button}
            onClick={() => {
              saveBlob(
                'phonenas-demo-config.json',
                new Blob([exportDemoConfig(config)], { type: 'application/json' }),
              )
              act(
                t(
                  'Préférences fictives exportées localement',
                  'Synthetic preferences exported locally',
                ),
              )
            }}
          >
            {t('Exporter la configuration', 'Export configuration')}
          </button>
          <label className={`${button} cursor-pointer`}>
            {t('Importer un JSON', 'Import JSON')}
            <input
              type="file"
              accept=".json,application/json"
              aria-label={t('Fichier de configuration JSON', 'JSON configuration file')}
              disabled={busy || !model.access.can('settings.configure')}
              className="mt-2 block max-w-full text-xs"
              onChange={async (event) => {
                if (!model.access.require('settings.configure')) return
                const file = event.target.files?.[0]
                event.target.value = ''
                const id = ++request.current
                setPending(null)
                setError(false)
                if (!file) {
                  setBusy(false)
                  return
                }
                setBusy(true)
                try {
                  if (file.size > maxConfigBytes) throw new Error('invalid-config')
                  const next = parseDemoConfig(await file.text())
                  if (id === request.current) setPending(next)
                } catch {
                  if (id === request.current) setError(true)
                } finally {
                  if (id === request.current) setBusy(false)
                }
              }}
            />
          </label>
          <PermissionButton
            action="settings.configure"
            className={button}
            onClick={() => {
              request.current++
              setPending(null)
              setBusy(false)
              setConfirmReset(true)
            }}
          >
            {t('Réinitialiser les préférences', 'Reset preferences')}
          </PermissionButton>
        </div>
        {busy && (
          <p role="status" className="mt-4 text-sm">
            {t('Lecture locale…', 'Reading locally…')}
          </p>
        )}
        {error && (
          <p role="alert" className="mt-4 text-sm text-amber-200">
            {t(
              'Import refusé : JSON v1 attendu, 4 Kio maximum, champs et valeurs autorisés uniquement. Aucune préférence modifiée.',
              'Import rejected: JSON v1 required, maximum 4 KiB, allowed fields and values only. No preferences changed.',
            )}
          </p>
        )}
      </section>
      {(pending || confirmReset) && (
        <Overlay
          title={t('Confirmer les préférences', 'Confirm preferences')}
          titleId="settings-confirm-title"
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          onClose={() => {
            setPending(null)
            setConfirmReset(false)
          }}
        >
          <p className="mb-3 text-sm">
            {confirmReset
              ? t(
                  'Remettre uniquement les préférences par défaut ? Les fichiers, alertes et tâches mock restent inchangés.',
                  'Reset preferences only? Mock files, alerts and tasks remain unchanged.',
                )
              : t(
                  'Vérifiez ces préférences avant application. Les autres données mock ne sont pas importées.',
                  'Review these preferences before applying. Other mock data is not imported.',
                )}
          </p>
          <pre className="max-h-64 overflow-auto whitespace-pre-wrap break-all rounded-lg bg-slate-950 p-3 text-xs">
            {exportDemoConfig(pending ?? defaultConfig)}
          </pre>
          <div className="mt-5 flex flex-wrap justify-end gap-2">
            <button
              className={button}
              onClick={() => {
                setPending(null)
                setConfirmReset(false)
              }}
            >
              {t('Annuler', 'Cancel')}
            </button>
            <PermissionButton
              action="settings.configure"
              className={button}
              onClick={() => {
                request.current++
                setBusy(false)
                applyConfig(pending ?? defaultConfig)
                setPending(null)
                setConfirmReset(false)
                setError(false)
                act(
                  t(
                    'Préférences fictives appliquées en mémoire',
                    'Synthetic preferences applied in memory',
                  ),
                )
              }}
            >
              {t('Appliquer les préférences', 'Apply preferences')}
            </PermissionButton>
          </div>
        </Overlay>
      )}
    </div>
  )
}
