import { useMemo, useRef, useState } from 'react'
import Overlay from './Overlay'
import PdfPreview from './PdfPreview'
import { createDemoPdf, saveBlob } from '../pdf'
import { captureReport, snapshotJson, snapshotLines, type ReportSource } from '../reports/snapshot'
export default function ReportsPanel({
  english,
  onEvent,
  source,
}: {
  english: boolean
  onEvent: (message: string) => void
  source: ReportSource
}) {
  const [snapshot, setSnapshot] = useState(() => captureReport(source, 1))
  const [history, setHistory] = useState(() => [captureReport(source, 1)])
  const nextRevision = useRef(2)
  const [preview, setPreview] = useState(false)
  const [email, setEmail] = useState(false)
  const t = (fr: string, en: string) => (english ? en : fr)
  const lines = useMemo(() => snapshotLines(snapshot, english), [snapshot, english])
  const stale =
    JSON.stringify(captureReport(source, snapshot.revision)) !== JSON.stringify(snapshot)
  const pdf = () => new Blob([new Uint8Array(createDemoPdf(lines))], { type: 'application/pdf' })
  const button =
    'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm hover:border-teal-400'
  return (
    <section
      className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-5"
      aria-label={t('Rapport dynamique fictif', 'Synthetic dynamic report')}
    >
      <h2>{t('Rapport hebdomadaire fictif', 'Synthetic weekly report')}</h2>
      <p className="text-sm text-slate-400">
        {t(
          'Instantané des compteurs de la session mock courante, pas un historique hebdomadaire réel. Tendances fixes de 48 points synthétiques sur 7 jours relatifs à T0, indépendantes du zoom Monitoring. Aucun nom saisi, fichier ou identifiant personnel inclus.',
          'Snapshot of current mock session counters, not actual weekly history. Fixed trends of 48 synthetic points over 7 days relative to T0, independent of Monitoring zoom. No entered name, file or personal identifier included.',
        )}
      </p>
      <p className="text-sm text-teal-300">
        {t('Instantané figé', 'Frozen snapshot')} #{snapshot.revision} ·{' '}
        {t('Services actifs', 'Running services')} {snapshot.servicesRunning}/
        {snapshot.servicesTotal} · {t('Sessions hotspot actives', 'Active hotspot sessions')}{' '}
        {snapshot.hotspotActive}/{snapshot.hotspotTotal}
      </p>
      <p role="status" className="text-xs text-amber-200">
        {stale
          ? t(
              'Les compteurs ont changé. Actualisez volontairement pour capturer un nouvel instantané ; aperçu, PDF, JSON et e-mail gardent le précédent.',
              'Counters changed. Refresh explicitly to capture a new snapshot; preview, PDF, JSON and email keep the previous one.',
            )
          : t(
              'Instantané à jour avec les compteurs courants. Seule une actualisation le remplace.',
              'Snapshot matches current counters. Only an explicit refresh replaces it.',
            )}
      </p>
      <label className="block text-sm">
        {t('Historique des instantanés (8 maximum)', 'Snapshot history (maximum 8)')}
        <select
          className="ml-3 rounded border border-slate-700 bg-slate-950 p-2"
          value={snapshot.revision}
          onChange={(e) => {
            const selected = history.find((row) => row.revision === Number(e.target.value))
            if (selected) setSnapshot(selected)
          }}
        >
          {history.map((row) => (
            <option key={row.revision} value={row.revision}>
              #{row.revision}
            </option>
          ))}
        </select>
      </label>
      <div className="flex flex-wrap gap-2">
        <button
          className={button}
          onClick={() => {
            const next = captureReport(source, nextRevision.current++)
            setHistory((rows) => [...rows, next].slice(-8))
            setSnapshot(next)
          }}
        >
          {t('Actualiser l’instantané', 'Refresh snapshot')}
        </button>
        <button className={button} onClick={() => setPreview(true)}>
          {t('Aperçu PDF', 'Preview PDF')}
        </button>
        <button
          className={button}
          onClick={() => {
            saveBlob('phonenas-report-demo.pdf', pdf())
            onEvent(t('Rapport PDF fictif téléchargé', 'Synthetic PDF report downloaded'))
          }}
        >
          {t('Télécharger le rapport PDF', 'Download PDF report')}
        </button>
        <button
          className={button}
          onClick={() => {
            saveBlob(
              'phonenas-report-demo.json',
              new Blob([snapshotJson(snapshot)], { type: 'application/json' }),
            )
            onEvent(t('Instantané JSON fictif téléchargé', 'Synthetic JSON snapshot downloaded'))
          }}
        >
          {t('Exporter l’instantané JSON', 'Export snapshot JSON')}
        </button>
        <button className={button} onClick={() => setEmail(true)}>
          {t('Simuler un envoi e-mail', 'Simulate email delivery')}
        </button>
      </div>
      <p className="text-xs text-slate-500">
        {t(
          'Premier instantané créé au chargement. Actualisez après vos actions. Documents conserve son PDF d’exemple fixe. Aucun serveur de messagerie connecté.',
          'First snapshot created on page load. Refresh after your actions. Documents keeps its fixed sample PDF. No mail server connected.',
        )}
      </p>
      {preview && (
        <Overlay
          title={t('Rapport PDF fictif', 'Synthetic PDF report')}
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          titleId="report-title"
          onClose={() => setPreview(false)}
        >
          <PdfPreview english={english} lines={lines} filename="phonenas-report-demo.pdf" />
        </Overlay>
      )}
      {email && (
        <Overlay
          title={t('Envoi e-mail fictif', 'Synthetic email delivery')}
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          titleId="email-title"
          onClose={() => setEmail(false)}
        >
          <div className="space-y-4 text-sm">
            <p>
              {t(
                'Destinataire fictif : demo@example.invalid',
                'Synthetic recipient: demo@example.invalid',
              )}
            </p>
            <p>
              {t('Pièce jointe : phonenas-report-demo.pdf', 'Attachment: phonenas-report-demo.pdf')}
            </p>
            <p>
              {t('Instantané figé', 'Frozen snapshot')} #{snapshot.revision} ·{' '}
              {t('Services actifs', 'Running services')} {snapshot.servicesRunning}/
              {snapshot.servicesTotal} · {t('Sessions hotspot actives', 'Active hotspot sessions')}{' '}
              {snapshot.hotspotActive}/{snapshot.hotspotTotal}
            </p>
            <p className="text-amber-200">
              {t(
                'Simulation uniquement. Ne saisissez aucune adresse personnelle.',
                'Simulation only. Do not enter personal email addresses.',
              )}
            </p>
            <button
              className={button}
              onClick={() => {
                setEmail(false)
                onEvent(
                  t(
                    'Envoi simulé terminé : aucun e-mail envoyé',
                    'Simulated delivery complete: no email sent',
                  ),
                )
              }}
            >
              {t('Confirmer la simulation', 'Confirm simulation')}
            </button>
          </div>
        </Overlay>
      )}
    </section>
  )
}
