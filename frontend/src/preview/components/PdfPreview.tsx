import { useEffect, useState } from 'react'
import { demoPdfBlob, reportLines, saveBlob } from '../pdf'
export default function PdfPreview({ english }: { english: boolean }) {
  const [url, setUrl] = useState('')
  useEffect(() => {
    const value = URL.createObjectURL(demoPdfBlob(english))
    setUrl(value)
    return () => URL.revokeObjectURL(value)
  }, [english])
  return (
    <section className="space-y-4">
      <p className="text-xs text-amber-200">
        {english
          ? 'Locally generated demo PDF. No personal file opened.'
          : 'PDF fictif genere localement. Aucun fichier personnel ouvert.'}
      </p>
      {url && (
        <iframe
          src={url}
          title={english ? 'Synthetic PDF preview' : 'Aperçu du PDF fictif'}
          className="h-80 w-full rounded-lg border border-slate-700 bg-white"
        />
      )}
      <details className="rounded-lg border border-slate-700 p-3" open>
        <summary className="cursor-pointer text-sm">
          {english
            ? 'Accessible text / viewer fallback'
            : 'Texte accessible / alternative au lecteur'}
        </summary>
        <div className="mt-3 space-y-2 text-xs text-slate-300">
          {reportLines(english).map((line) => (
            <p key={line}>{line}</p>
          ))}
        </div>
      </details>
      <button
        className="min-h-11 rounded-lg bg-teal-400 px-4 py-2 text-sm text-slate-950"
        onClick={() => saveBlob('phonenas-demo.pdf', demoPdfBlob(english))}
      >
        {english ? 'Download PDF sample' : 'Télécharger le PDF fictif'}
      </button>
    </section>
  )
}
