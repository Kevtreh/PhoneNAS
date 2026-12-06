import EmptyState from './EmptyState'
import { useProtectedState } from '../access/useProtectedState'
import PermissionButton from '../access/PermissionButton'
import { useState } from 'react'
import Overlay from './Overlay'
const samples = [
  { id: 'cache', fr: 'Caches applicatifs', en: 'Application caches', mb: 80, files: 24 },
  { id: 'temporary', fr: 'Fichiers temporaires', en: 'Temporary files', mb: 28, files: 12 },
  { id: 'logs', fr: 'Anciens logs', en: 'Old logs', mb: 16, files: 8 },
] as const
const button =
  'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm hover:border-teal-400 disabled:opacity-40'
export default function CleanupPanel({
  english,
  blocked,
  onEvent,
}: {
  english: boolean
  blocked: boolean
  onEvent: (message: string) => void
}) {
  const t = (fr: string, en: string) => (english ? en : fr)
  const [preview, setPreview] = useState(false)
  const [selected, setSelected] = useState<string[]>([])
  const [removed, setRemoved] = useProtectedState<string[]>('maintenance.execute', [])
  const [confirm, setConfirm] = useState(false)
  const [result, setResult] = useState<{ mb: number; files: number } | null>(null)
  const candidates = samples.filter((row) => !removed.includes(row.id))
  const chosen = candidates.filter((row) => selected.includes(row.id))
  const mb = chosen.reduce((sum, row) => sum + row.mb, 0)
  const files = chosen.reduce((sum, row) => sum + row.files, 0)
  return (
    <section
      aria-label={t('Nettoyage simulé détaillé', 'Detailed simulated cleanup')}
      className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4 sm:p-6"
    >
      <h2>{t('Nettoyage · aperçu sans suppression', 'Cleanup · preview without deletion')}</h2>
      <p className="my-4 text-sm text-slate-400">
        {t(
          'Inventaire prédéfini, aucun disque parcouru. Les catégories ne contiennent aucun chemin ni fichier personnel. L’exécution ne modifie que cet inventaire en mémoire.',
          'Predefined inventory, no disk scanned. Categories contain no paths or personal files. Execution only changes this in-memory inventory.',
        )}
      </p>
      <button
        className={button}
        onClick={() => {
          setPreview(true)
          setSelected([])
        }}
      >
        {t('Aperçu nettoyage', 'Preview cleanup')}
      </button>
      {blocked && (
        <p className="mt-3 text-xs text-amber-200">
          {t(
            'Maintenance active : aperçu autorisé, exécution bloquée.',
            'Maintenance active: preview allowed, execution blocked.',
          )}
        </p>
      )}
      {preview && (
        <div className="mt-5 space-y-4">
          <fieldset>
            <legend className="mb-3 text-sm">
              {t('Catégories fictives à nettoyer', 'Synthetic categories to clean')}
            </legend>
            {candidates.map((row) => (
              <label
                key={row.id}
                className="flex min-h-12 flex-wrap items-center gap-3 border-t border-slate-800 py-3 text-sm"
              >
                <input
                  type="checkbox"
                  className="h-5 w-5"
                  checked={selected.includes(row.id)}
                  onChange={(event) =>
                    setSelected((values) =>
                      event.target.checked
                        ? [...values, row.id]
                        : values.filter((value) => value !== row.id),
                    )
                  }
                />
                <span>{english ? row.en : row.fr}</span>
                <span className="text-xs text-slate-400">
                  {row.files} {t('fichiers', 'files')} · {row.mb} {t('Mo', 'MB')}
                </span>
              </label>
            ))}
          </fieldset>
          {!candidates.length && (
            <EmptyState>
              {t(
                'Inventaire fictif vide. Aucun autre élément à nettoyer.',
                'Synthetic inventory empty. Nothing else to clean.',
              )}
            </EmptyState>
          )}
          <p className="text-sm text-teal-300" aria-live="polite">
            {t('Sélection', 'Selection')} : {files} {t('fichiers', 'files')} · {mb} {t('Mo', 'MB')}
          </p>
          <PermissionButton
            action="maintenance.execute"
            className={button}
            disabled={blocked || !chosen.length}
            onClick={() => {
              if (!blocked && chosen.length) setConfirm(true)
            }}
          >
            {t('Simuler le nettoyage sélectionné', 'Simulate selected cleanup')}
          </PermissionButton>
        </div>
      )}
      {result && (
        <p role="status" className="mt-4 text-sm text-teal-300">
          {t('Simulation terminée', 'Simulation completed')} : {result.files}{' '}
          {t('fichiers fictifs retirés de l’inventaire', 'synthetic files removed from inventory')}{' '}
          · {result.mb} {t('Mo fictifs', 'synthetic MB')}.{' '}
          {t('Espace disque réel inchangé.', 'Actual disk space unchanged.')}
        </p>
      )}
      {confirm && (
        <Overlay
          title={t('Confirmer le nettoyage fictif', 'Confirm synthetic cleanup')}
          titleId="cleanup-confirm-title"
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          onClose={() => setConfirm(false)}
        >
          <p className="text-sm">
            {chosen.map((row) => (english ? row.en : row.fr)).join(', ')} · {files}{' '}
            {t('fichiers', 'files')} · {mb} {t('Mo', 'MB')}
          </p>
          <p className="mt-3 text-sm text-slate-400">
            {t(
              'Aucune suppression réelle. La simulation retire seulement les catégories sélectionnées de la liste jusqu’au rechargement.',
              'No actual deletion. The simulation only removes selected categories from the list until reload.',
            )}
          </p>
          {blocked && (
            <p role="status" className="mt-3 text-amber-200">
              {t(
                'Maintenance active : confirmation bloquée.',
                'Maintenance active: confirmation blocked.',
              )}
            </p>
          )}
          <div className="mt-5 flex flex-wrap justify-end gap-2">
            <button className={button} onClick={() => setConfirm(false)}>
              {t('Annuler', 'Cancel')}
            </button>
            <PermissionButton
              action="maintenance.execute"
              className={button}
              disabled={blocked || !chosen.length}
              onClick={() => {
                if (blocked || !chosen.length) return
                setRemoved((values) => [...values, ...chosen.map((row) => row.id)])
                setResult({ mb, files })
                setSelected([])
                setConfirm(false)
                onEvent(
                  t(
                    'Nettoyage fictif terminé sans suppression réelle',
                    'Synthetic cleanup completed without actual deletion',
                  ),
                )
              }}
            >
              {t('Confirmer la simulation', 'Confirm simulation')}
            </PermissionButton>
          </div>
        </Overlay>
      )}
    </section>
  )
}
