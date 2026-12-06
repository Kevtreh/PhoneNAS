import LoadScenario from '../monitoring/LoadScenario'
import PermissionButton from '../access/PermissionButton'
import type { DemoState } from '../hooks/useDemoState'
export default function SecurityPage({ model }: { model: DemoState }) {
  const {
    localize,
    section,
    extraPort,
    setExtraPort,
    totp,
    setTotp,
    sessionActive,
    setSessionActive,
    backups,
    setBackups,
    events,
    t,
    act,
    card,
    button,
  } = model
  return (
    <div hidden={section !== 'Sécurité'}>
      <LoadScenario english={model.english}>
        <div className="grid gap-5 lg:grid-cols-2">
          <section className={card}>
            <h2>{t('Exposition simulée', 'Simulated exposure')}</h2>
            <p className="my-4 text-sm text-slate-400">443 / HTTPS · 8022 / SSH · LAN</p>
            <p className={extraPort ? 'text-amber-300' : 'text-teal-300'}>
              {extraPort
                ? t('Écart détecté : port 8080 inattendu', 'Mismatch: unexpected port 8080')
                : t('Ports conformes à la liste attendue', 'Ports match expected list')}
            </p>
            <PermissionButton
              action="security.manage"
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
            </PermissionButton>
            <p className="mt-4 text-xs text-slate-500">
              {t(
                'Aucune preuve de pare-feu, TLS ou VPN réel.',
                'No evidence of actual firewall, TLS or VPN.',
              )}
            </p>
          </section>
          <section className={card}>
            <h2>{t('Authentification et sessions', 'Authentication & sessions')}</h2>
            <PermissionButton
              action="security.manage"
              className={`${button} my-4`}
              onClick={() => {
                setTotp(!totp)
                act(t('Politique 2FA fictive modifiée', 'Synthetic 2FA policy changed'))
              }}
            >
              2FA : {totp ? 'ON' : 'OFF'}
            </PermissionButton>
            <div className="flex items-center justify-between gap-3 text-sm">
              <span>Firefox · Demo {sessionActive ? '●' : '○'}</span>
              <PermissionButton
                action="security.manage"
                className={button}
                disabled={!sessionActive}
                onClick={() => {
                  setSessionActive(false)
                  act(t('Session fictive révoquée', 'Synthetic session revoked'))
                }}
              >
                {t('Révoquer', 'Revoke')}
              </PermissionButton>
            </div>
          </section>
          <section className={card}>
            <h2>{t('Sauvegardes chiffrées', 'Encrypted backups')}</h2>
            <p className="my-4 text-sm text-slate-400">
              {backups} snapshots · Restic · {t('simulés uniquement', 'simulated only')}
            </p>
            <div className="flex flex-wrap gap-2">
              <PermissionButton
                action="maintenance.execute"
                className={button}
                disabled={model.maintenance || backups >= 20}
                onClick={() => {
                  model.runHeavy(() => {
                    setBackups((value) => Math.min(value + 1, 20))
                    act(
                      t(
                        'Snapshot fictif créé, aucun chiffrement exécuté',
                        'Synthetic snapshot created, no encryption executed',
                      ),
                    )
                  })
                }}
              >
                {t('Sauvegarder', 'Back up')}
              </PermissionButton>
              <PermissionButton
                action="maintenance.execute"
                className={button}
                disabled={model.maintenance}
                onClick={() =>
                  model.runHeavy(() =>
                    act(
                      t(
                        'Recette de restauration simulée : empreintes et SQLite OK. Aucune base remplacée.',
                        'Simulated restore: checksums and SQLite OK. No database replaced.',
                      ),
                    ),
                  )
                }
              >
                {t('Tester la restauration', 'Test restore')}
              </PermissionButton>
            </div>
          </section>
          <section className={card}>
            <h2>{t('Journal d’audit fictif', 'Synthetic audit log')}</h2>
            {events.slice(0, 6).map((event, i) => (
              <p key={i} className="mt-3 text-xs text-slate-400">
                demo-admin · {localize(event)}
              </p>
            ))}
          </section>
        </div>
      </LoadScenario>
    </div>
  )
}
