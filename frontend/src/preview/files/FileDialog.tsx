import PermissionButton from '../access/PermissionButton'
import PdfPreview from '../components/PdfPreview'
import { ArrowDownToLine } from 'lucide-react'
import Overlay from '../components/Overlay'
import type { FileModel } from './useFileWorkspace'
import { btn, input } from './styles'
export default function FileDialog({
  model,
  onEvent,
}: {
  model: FileModel
  onEvent: (message: string) => void
}) {
  const {
    t,
    english,
    displayName,
    items,
    dialog,
    setDialog,
    name,
    setName,
    target,
    setTarget,
    expires,
    setExpires,
    inside,
    update,
    download,
    submit,
    active,
    validationError,
    moveError,
  } = model
  if (!dialog) return null
  return (
    <Overlay
      title={
        {
          preview: t('Aperçu', 'Preview'),
          share: t('Partager', 'Share'),
          rename: t('Renommer', 'Rename'),
          move: t('Déplacer', 'Move'),
          delete: t('Suppression définitive', 'Permanent deletion'),
          new: t('Nouveau dossier', 'New folder'),
        }[dialog.action]
      }
      titleId="file-dialog-title"
      closeLabel={t('Fermer la fenêtre', 'Close dialog')}
      onClose={() => setDialog(null)}
    >
      {dialog.action === 'preview' && active && (
        <>
          <p className="mb-4 break-all text-sm text-slate-400">{displayName(active)}</p>
          {active.kind === 'pdf' ? (
            <PdfPreview english={english} />
          ) : active.kind === 'image' ? (
            <svg
              role="img"
              aria-label={t('Paysage fictif', 'Synthetic landscape')}
              viewBox="0 0 600 360"
              className="w-full rounded-lg"
            >
              <rect width="600" height="360" fill="#172554" />
              <circle cx="440" cy="90" r="40" fill="#fbbf24" />
              <path d="M0 360L200 100L400 360Z" fill="#14b8a6" />
              <path d="M200 360L420 180L600 360Z" fill="#0f766e" />
            </svg>
          ) : (
            <div className="rounded-lg bg-slate-950 p-6 text-sm leading-7 text-slate-300">
              <h3 className="mb-4 font-semibold">PhoneNAS · DEMO</h3>
              <p>
                {t(
                  'Bienvenue dans votre espace de fichiers. Ce document est un exemple synthétique et ne contient aucune donnée privée.',
                  'Welcome to your file workspace. This is a synthetic document with no private data.',
                )}
              </p>
            </div>
          )}
          <button
            className={`${btn} mt-4 flex items-center gap-2`}
            onClick={() => download(active)}
          >
            <ArrowDownToLine size={15} />
            {t('Télécharger cet exemple', 'Download sample')}
          </button>
        </>
      )}
      {dialog.action === 'share' && (
        <div className="space-y-4">
          <p className="break-all text-sm text-slate-400">{active ? displayName(active) : ''}</p>
          <label className="block text-sm">
            {t('Expiration', 'Expiry')}
            <select
              className={`${input} mt-2`}
              value={expires}
              onChange={(e) => setExpires(e.target.value)}
            >
              {['1 h', '24 h', '7 j'].map((value) => (
                <option key={value} value={value}>
                  {value === '7 j' ? t('7 j', '7 d') : value}
                </option>
              ))}
            </select>
          </label>
          <p className="rounded-lg bg-slate-950 p-3 text-sm">
            {t('Permission : lecture seule', 'Permission: read only')}
          </p>
          <p className="text-xs text-amber-200">
            {t(
              'Partage fictif uniquement. Aucun lien public, mot de passe ou e-mail réel.',
              'Synthetic sharing only. No real public link, password or email.',
            )}
          </p>
          {active?.shared && (
            <PermissionButton
              action="files.write"
              className={btn}
              onClick={() => {
                update(dialog.ids, { shared: false })
                setDialog(null)
                onEvent(t('Partage fictif révoqué', 'Synthetic share revoked'))
              }}
            >
              {t('Révoquer le partage', 'Revoke share')}
            </PermissionButton>
          )}
        </div>
      )}
      {['rename', 'new'].includes(dialog.action) && (
        <label className="block text-sm">
          {t('Nom', 'Name')}
          <input
            className={`${input} mt-2`}
            value={name}
            maxLength={100}
            onChange={(e) => setName(e.target.value)}
            autoComplete="off"
          />
          {validationError && (
            <span className="mt-2 block text-xs text-amber-200">
              {t(
                'Nom unique, non vide, sans séparateur (100 caractères max).',
                'Use a unique non-empty name without separators (100 characters max).',
              )}
            </span>
          )}
        </label>
      )}
      {dialog.action === 'move' && (
        <label className="block text-sm">
          {t('Dossier de destination', 'Destination folder')}
          <select
            className={`${input} mt-2`}
            value={target}
            onChange={(e) => setTarget(Number(e.target.value))}
          >
            <option value={0}>{t('Mon stockage', 'My storage')}</option>
            {items
              .filter(
                (item) =>
                  item.kind === 'folder' &&
                  !item.trashed &&
                  !dialog.ids.some((id) => inside(item.id, id)),
              )
              .map((item) => (
                <option key={item.id} value={item.id}>
                  {displayName(item)}
                </option>
              ))}
          </select>
          {moveError && (
            <span className="mt-2 block text-xs text-amber-200">
              {t(
                'Destination invalide ou nom déjà présent.',
                'Invalid destination or duplicate name.',
              )}
            </span>
          )}
        </label>
      )}
      {dialog.action === 'delete' && (
        <p className="text-sm text-rose-200">
          {t(
            'Supprimer définitivement ces exemples de la mémoire de démonstration ? Cette action ne touche aucun fichier réel.',
            'Permanently remove these examples from demo memory? No actual file is affected.',
          )}
        </p>
      )}
      {dialog.action !== 'preview' && (
        <div className="mt-6 flex justify-end gap-2">
          <button className={btn} onClick={() => setDialog(null)}>
            {t('Annuler', 'Cancel')}
          </button>
          <PermissionButton
            action="files.write"
            className="rounded-lg bg-teal-400 px-4 py-2 text-sm font-medium text-slate-950 disabled:opacity-40"
            disabled={!!validationError || !!moveError}
            onClick={submit}
          >
            {dialog.action === 'share'
              ? t('Enregistrer le partage fictif', 'Save synthetic share')
              : t('Confirmer', 'Confirm')}
          </PermissionButton>
        </div>
      )}
    </Overlay>
  )
}
