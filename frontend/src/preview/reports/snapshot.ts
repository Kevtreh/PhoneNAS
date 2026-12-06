import { sampleSeries, summarize } from '../monitoring/series'
export type ReportSource = {
  cpuCurrent?: number | null
  temperatureCurrent?: number | null
  storageCurrent?: number | null
  servicesRunning: number
  servicesTotal: number
  alertsOpen: number
  alertsAcknowledged: number
  alertsResolved: number
  criticalOpen: number
  backups: number
  maintenance: boolean
  hotspotActive: number
  hotspotTotal: number
  subscribersActive: number
  vouchersAvailable: number
  trafficMb: number
}
export type ReportSnapshot = ReportSource & {
  revision: number
  cpuMean: number | null
  cpuDelta: number | null
  temperatureMean: number | null
}
const metricValue = (value: number | null | undefined, max: number) =>
  typeof value === 'number' && Number.isFinite(value) && value >= 0 && value <= max
    ? Math.round(value * 10) / 10
    : null
const count = (value: number) =>
  Number.isFinite(value) ? Math.min(1000000, Math.max(0, Math.floor(value))) : 0
/** Copy only aggregate allowlisted fields. Never retain objects, aliases, paths, events or files. */
export function captureReport(source: ReportSource, revision: number): Readonly<ReportSnapshot> {
  const cpu = sampleSeries('cpu', '7d')
  const first = cpu[0]?.value,
    last = cpu[cpu.length - 1]?.value
  return Object.freeze({
    revision: count(revision),
    cpuCurrent: metricValue(source.cpuCurrent, 100),
    temperatureCurrent: metricValue(source.temperatureCurrent, 80),
    storageCurrent: metricValue(source.storageCurrent, 100),
    servicesRunning: count(source.servicesRunning),
    servicesTotal: count(source.servicesTotal),
    alertsOpen: count(source.alertsOpen),
    alertsAcknowledged: count(source.alertsAcknowledged),
    alertsResolved: count(source.alertsResolved),
    criticalOpen: count(source.criticalOpen),
    backups: count(source.backups),
    maintenance: source.maintenance === true,
    hotspotActive: count(source.hotspotActive),
    hotspotTotal: count(source.hotspotTotal),
    subscribersActive: count(source.subscribersActive),
    vouchersAvailable: count(source.vouchersAvailable),
    trafficMb: count(source.trafficMb),
    cpuMean: summarize(cpu).mean,
    cpuDelta: first == null || last == null ? null : Math.round((last - first) * 10) / 10,
    temperatureMean: summarize(sampleSeries('temperature', '7d')).mean,
  })
}
export function snapshotLines(snapshot: Readonly<ReportSnapshot>, english: boolean): string[] {
  const t = (fr: string, en: string) => (english ? en : fr)
  const n = (value: number | null) =>
    value === null ? t('indisponible', 'unavailable') : String(value)
  return [
    t('PhoneNAS - Rapport hebdomadaire fictif', 'PhoneNAS - Weekly demo report'),
    t(
      'DONNEES FICTIVES - PAS UN RAPPORT DE PRODUCTION',
      'SYNTHETIC DATA - NOT A PRODUCTION REPORT',
    ),
    `${t('Instantane', 'Snapshot')} #${snapshot.revision}`,
    t(
      'Compteurs : session courante, pas incidents hebdomadaires.',
      'Counters: current session, not weekly incidents.',
    ),
    t(
      'Tendances : 48 points synthetiques sur 7j relatifs a T0.',
      'Trends: 48 synthetic points over 7d relative to T0.',
    ),
    `${t('Session courante CPU / batterie / disque', 'Current session CPU / battery / disk')} : ${n(snapshot.cpuCurrent ?? null)} % / ${n(snapshot.temperatureCurrent ?? null)} C / ${n(snapshot.storageCurrent ?? null)} %`,
    `${t('Services actifs', 'Running services')} : ${snapshot.servicesRunning} / ${snapshot.servicesTotal}`,
    `${t('Alertes ouvertes / acquittees / resolues', 'Alerts open / acknowledged / resolved')} : ${snapshot.alertsOpen} / ${snapshot.alertsAcknowledged} / ${snapshot.alertsResolved}`,
    `${t('Critiques non resolues', 'Unresolved critical alerts')} : ${snapshot.criticalOpen}`,
    `${t('Snapshots configuration fictifs', 'Synthetic configuration snapshots')} : ${snapshot.backups}`,
    `${t('Maintenance simulee', 'Simulated maintenance')} : ${snapshot.maintenance ? 'ON' : 'OFF'}`,
    `${t('Sessions hotspot actives', 'Active hotspot sessions')} : ${snapshot.hotspotActive} / ${snapshot.hotspotTotal}`,
    `${t('Abonnes actifs / vouchers disponibles', 'Active subscribers / available vouchers')} : ${snapshot.subscribersActive} / ${snapshot.vouchersAvailable}`,
    `${t('Trafic total fictif', 'Total synthetic traffic')} : ${snapshot.trafficMb} MB`,
    `${t('CPU moyen fictif', 'Synthetic mean CPU')} : ${n(snapshot.cpuMean)} %`,
    `${t('Variation CPU fictive debut-fin', 'Synthetic first-last CPU change')} : ${n(snapshot.cpuDelta)} ${t('points de pourcentage', 'percentage points')}`,
    `${t('Temperature batterie moyenne fictive', 'Synthetic mean battery temperature')} : ${n(snapshot.temperatureMean)} C`,
    t(
      'Lacunes exclues des moyennes, pas remplacees par zero.',
      'Gaps excluded from means, not replaced with zero.',
    ),
    t(
      'Aucun nom, fichier, adresse ou identifiant personnel inclus.',
      'No personal name, file, address or identifier included.',
    ),
    t('Envoi e-mail simule. Aucun message envoye.', 'Email delivery simulated. No message sent.'),
  ]
}
export function snapshotJson(snapshot: Readonly<ReportSnapshot>): string {
  const { revision, ...source } = snapshot
  return JSON.stringify(
    { version: 1, mode: 'synthetic-only', ...captureReport(source, revision) },
    null,
    2,
  )
}
