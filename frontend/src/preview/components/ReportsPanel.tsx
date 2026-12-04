import { useState } from 'react'
import Overlay from './Overlay'
import PdfPreview from './PdfPreview'
import { demoPdfBlob, saveBlob } from '../pdf'
export default function ReportsPanel({
  english,
  onEvent,
}: {
  english: boolean
  onEvent: (message: string) => void
}) {
  const [preview, setPreview] = useState(false)
  const [email, setEmail] = useState(false)
  const t = (fr: string, en: string) => (english ? en : fr)
  const button =
    'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm hover:border-teal-400'
  return (
    <section className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
      <h2>{t('Rapport hebdomadaire fictif', 'Synthetic weekly report')}</h2>
      <p className="text-sm text-slate-400">
        {t(
          'PDF local et parcours e-mail simulé. Aucun serveur de messagerie connecté.',
          'Local PDF and simulated email flow. No mail server connected.',
        )}
      </p>
      <div className="flex flex-wrap gap-2">
        <button className={button} onClick={() => setPreview(true)}>
          {t('Aperçu PDF', 'Preview PDF')}
        </button>
        <button
          className={button}
          onClick={() => {
            saveBlob('phonenas-report-demo.pdf', demoPdfBlob(english))
            onEvent(t('Rapport PDF fictif téléchargé', 'Synthetic PDF report downloaded'))
          }}
        >
          {t('Télécharger le rapport PDF', 'Download PDF report')}
        </button>
        <button className={button} onClick={() => setEmail(true)}>
          {t('Simuler un envoi e-mail', 'Simulate email delivery')}
        </button>
      </div>
      {preview && (
        <Overlay
          title={t('Rapport PDF fictif', 'Synthetic PDF report')}
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          titleId="report-title"
          onClose={() => setPreview(false)}
        >
          <PdfPreview english={english} />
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
