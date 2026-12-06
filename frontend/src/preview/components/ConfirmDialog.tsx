import type { ReactNode } from 'react'
import Overlay from './Overlay'
import PermissionButton from '../access/PermissionButton'
import type { Action } from '../access/policy'
/** Consistent, cancellable confirmation. The caller must also recheck domain constraints. */
export default function ConfirmDialog({
  english,
  title,
  titleId,
  action,
  confirmLabel,
  onConfirm,
  onCancel,
  disabled = false,
  children,
}: {
  english: boolean
  title: string
  titleId: string
  action: Action
  confirmLabel: string
  onConfirm: () => void
  onCancel: () => void
  disabled?: boolean
  children: ReactNode
}) {
  const button = 'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm disabled:opacity-40'
  return (
    <Overlay
      title={title}
      titleId={titleId}
      closeLabel={english ? 'Close dialog' : 'Fermer la fenêtre'}
      onClose={onCancel}
    >
      <div className="space-y-4 text-sm">{children}</div>
      <div className="mt-5 flex flex-wrap justify-end gap-3">
        <button type="button" className={button} onClick={onCancel}>
          {english ? 'Cancel' : 'Annuler'}
        </button>
        <PermissionButton
          type="button"
          action={action}
          className={button}
          disabled={disabled}
          onClick={onConfirm}
        >
          {confirmLabel}
        </PermissionButton>
      </div>
    </Overlay>
  )
}
