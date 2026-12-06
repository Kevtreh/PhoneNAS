import { useState } from 'react'
import { useProtectedState } from '../access/useProtectedState'
import PermissionButton from '../access/PermissionButton'
import Overlay from '../components/Overlay'
import type { Item } from './data'
import type { FileModel } from './useFileWorkspace'
export default function RecoveryPanel({ model }: { model: FileModel }) {
  const { t } = model
  const [backup, setBackup] = useProtectedState<Item[] | null>('files.write', null)
  const [confirm, setConfirm] = useState(false)
  const [status, setStatus] = useState<'' | 'saved' | 'restored'>('')
  const button = 'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm'
  return (
    <section className="my-4 space-y-3 rounded-xl border border-slate-700 p-4">
      <h3>
        {t('Sauvegarde et restauration du catalogue mock', 'Mock catalogue backup and restore')}
      </h3>
      <p className="text-sm text-slate-400">
        {t(
          'Un point mémoire, 200 entrées maximum, corbeille incluse. Aucune sauvegarde de contenu ni chiffrement réel. Restaurer remplace le catalogue ; aperçu des nombres et confirmation obligatoires. Recharger perd le point.',
          'One in-memory point, maximum 200 entries including trash. No content backup or actual encryption. Restore replaces the catalogue; count preview and confirmation required. Reload loses the point.',
        )}
      </p>
      <p>
        {model.items.length} {t('entrées courantes', 'current entries')} · {backup?.length ?? 0}{' '}
        {t('dans le point mémoire', 'in memory checkpoint')}
      </p>
      <PermissionButton
        action="files.write"
        className={button}
        disabled={model.items.length > 200}
        onClick={() => {
          if (model.items.length > 200) return
          setBackup(model.items.map((row) => ({ ...row })))
          setStatus('saved')
        }}
      >
        {t('Capturer le catalogue mock', 'Capture mock catalogue')}
      </PermissionButton>
      <PermissionButton
        action="files.write"
        className={button}
        disabled={!backup}
        onClick={() => setConfirm(true)}
      >
        {t('Prévisualiser la restauration du catalogue', 'Preview catalogue restore')}
      </PermissionButton>
      <p role="status">
        {status === 'saved'
          ? t('Point mémoire enregistré', 'Memory checkpoint saved')
          : status === 'restored'
            ? t(
                'Catalogue mock restauré, transferts abandonnés',
                'Mock catalogue restored, transfers discarded',
              )
            : ''}
      </p>
      {confirm && backup && (
        <Overlay
          title={t('Restaurer le catalogue fictif ?', 'Restore synthetic catalogue?')}
          titleId="restore-catalogue-title"
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          onClose={() => setConfirm(false)}
        >
          <p>
            {model.items.length} → {backup.length}{' '}
            {t(
              'entrées ; les changements depuis la capture seront perdus dans la démo.',
              'entries; demo changes since capture will be lost.',
            )}
          </p>
          <button className={button} onClick={() => setConfirm(false)}>
            {t('Annuler', 'Cancel')}
          </button>
          <PermissionButton
            action="files.write"
            className={button}
            onClick={() => {
              if (!model.access.require('files.write')) return
              model.setItems(backup.map((row) => ({ ...row })))
              model.setTransfers([])
              model.changePlace('files')
              setConfirm(false)
              setStatus('restored')
            }}
          >
            {t('Confirmer la restauration du catalogue', 'Confirm catalogue restore')}
          </PermissionButton>
        </Overlay>
      )}
    </section>
  )
}
