import { useState } from 'react'
import { saveBlob } from '../pdf'
import { demoDiagnostic } from '../diagnostic'
export default function DiagnosticPanel({ english }: { english: boolean }) {
  const t = (fr: string, en: string) => (english ? en : fr)
  const [status, setStatus] = useState<'idle' | 'copied' | 'failed'>('idle')
  const report = demoDiagnostic(english)
  const button =
    'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm hover:border-teal-400'
  return (
    <section
      aria-label={t('Diagnostic de démonstration', 'Demo diagnostics')}
      className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4 sm:p-6"
    >
      <h2>{t('À propos et diagnostic', 'About & diagnostics')}</h2>
      <p className="my-4 text-sm text-slate-400">
        {t(
          'Rapport local limité au mode de démonstration. Aucune détection des dépendances du téléphone : leur version et leur disponibilité restent inconnues.',
          'Local report limited to demo mode. No phone dependency detection: their versions and availability remain unknown.',
        )}
      </p>
      <p className="mb-4 text-xs text-amber-200">
        {t(
          'Ne contient ni URL, ni adresse IP, ni identifiant, ni contenu de fichier, ni valeur saisie. Aucun rapport envoyé.',
          'Contains no URL, IP address, identifier, file content or entered value. No report is sent.',
        )}
      </p>
      <label className="block text-sm">
        {t('Diagnostic JSON à sélectionner ou copier', 'Diagnostic JSON to select or copy')}
        <textarea
          readOnly
          rows={14}
          spellCheck={false}
          value={report}
          className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 p-3 font-mono text-xs"
        />
      </label>
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          className={button}
          onClick={async () => {
            try {
              if (!navigator.clipboard?.writeText) throw new Error('unavailable')
              await navigator.clipboard.writeText(report)
              setStatus('copied')
            } catch {
              setStatus('failed')
            }
          }}
        >
          {t('Copier le diagnostic', 'Copy diagnostics')}
        </button>
        <button
          className={button}
          onClick={() =>
            saveBlob(
              'phonenas-demo-diagnostic.json',
              new Blob([report], { type: 'application/json' }),
            )
          }
        >
          {t('Télécharger le diagnostic', 'Download diagnostics')}
        </button>
      </div>
      <p role="status" className="mt-3 text-xs text-teal-300">
        {status === 'copied'
          ? t('Diagnostic copié localement.', 'Diagnostics copied locally.')
          : status === 'failed'
            ? t(
                'Copie indisponible. Sélectionnez le texte ci-dessus ou téléchargez le JSON.',
                'Copy unavailable. Select the text above or download the JSON.',
              )
            : ''}
      </p>
    </section>
  )
}
