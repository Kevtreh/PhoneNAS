export default function CapabilitiesPanel({ english }: { english: boolean }) {
  const t = (fr: string, en: string) => (english ? en : fr)
  return (
    <details className="rounded-xl border border-slate-700 p-4">
      <summary>
        {t('Capacités et limites de cette version', 'Capabilities and limits of this version')}
      </summary>
      <ul className="mt-3 list-inside list-disc space-y-2 text-sm">
        <li>
          {t(
            'SIMULÉ : rôles UI, fichiers/catalogue, services/healthchecks, alertes, maintenance, hotspot, rapports. Mémoire de session seulement.',
            'SIMULATED: UI roles, files/catalogue, services/health checks, alerts, maintenance, hotspot, reports. Session memory only.',
          )}
        </li>
        <li>
          {t(
            'INDISPONIBLE DANS LA DÉMO : téléphone, routeur, capteurs, SMART, serveur de messagerie, fournisseurs réseau. Aucun identifiant requis.',
            'UNAVAILABLE IN DEMO: phone, router, sensors, SMART, mail server, network providers. No credentials required.',
          )}
        </li>
        <li>
          {t(
            'NON IMPLÉMENTÉ ICI : RBAC serveur connecté, SFTP/SMB E08 et exposition backend F07. Backend existant séparé : absence de connexion mock ne signifie pas absence de backend.',
            'NOT IMPLEMENTED HERE: connected server RBAC, SFTP/SMB E08 and backend exposure F07. Existing backend is separate: no mock connection does not mean no backend.',
          )}
        </li>
        <li>
          {t(
            'RÉSERVES : E08 bloqué/non abandonné ; VPN/TLS/intégrations réelles partielles ; Android/USB/performance/stabilité matériels reportés. Cette démo ne les valide pas.',
            'RESERVATIONS: E08 blocked/not abandoned; actual VPN/TLS/integrations partial; Android/USB/hardware performance/stability deferred. This demo does not validate them.',
          )}
        </li>
      </ul>
    </details>
  )
}
