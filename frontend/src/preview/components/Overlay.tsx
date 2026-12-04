import { useEffect, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { X } from 'lucide-react'

type Props = {
  title: string
  closeLabel: string
  onClose: () => void
  children: ReactNode
  drawer?: boolean
  titleId: string
}
/** Shared modal: focus containment, Escape, scroll lock and focus restoration. */
export default function Overlay({
  title,
  closeLabel,
  onClose,
  children,
  drawer = false,
  titleId,
}: Props) {
  const panel = useRef<HTMLDivElement>(null)
  const close = useRef(onClose)
  useEffect(() => {
    close.current = onClose
  }, [onClose])
  useEffect(() => {
    const trigger = document.activeElement as HTMLElement | null
    const previousOverflow = document.body.style.overflow
    const app = document.querySelector<HTMLElement>('.demo-app')
    const wasInert = app?.inert ?? false
    if (app) app.inert = true
    document.body.style.overflow = 'hidden'
    const nodes = () =>
      panel.current?.querySelectorAll<HTMLElement>(
        'button:not(:disabled), input:not(:disabled), select:not(:disabled), a[href], [tabindex="0"]',
      )
    const first = () => nodes()?.[0] ?? panel.current
    first()?.focus()
    const trap = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault()
        event.stopPropagation()
        close.current()
        return
      }
      if (event.key !== 'Tab') return
      const elements = nodes()
      const last = elements?.[elements.length - 1]
      if (event.shiftKey && document.activeElement === first()) {
        event.preventDefault()
        last?.focus()
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault()
        first()?.focus()
      }
    }
    const contain = (event: FocusEvent) => {
      if (!panel.current?.contains(event.target as Node)) first()?.focus()
    }
    document.addEventListener('keydown', trap)
    document.addEventListener('focusin', contain)
    return () => {
      document.body.style.overflow = previousOverflow
      if (app) app.inert = wasInert
      document.removeEventListener('keydown', trap)
      document.removeEventListener('focusin', contain)
      if (trigger?.isConnected) trigger.focus()
    }
  }, [])
  return createPortal(
    <div
      className={`demo-overlay fixed inset-0 z-[70] flex bg-black/70 ${drawer ? 'justify-start' : 'items-end justify-center sm:items-center sm:p-4'}`}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <div
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        className={
          drawer
            ? 'mobile-drawer flex w-[min(88vw,22rem)] flex-col overflow-y-auto border-r border-slate-700 bg-slate-950 p-4 shadow-2xl'
            : 'mobile-sheet w-full max-w-lg overflow-y-auto rounded-t-2xl border border-slate-700 bg-slate-900 p-4 shadow-2xl sm:rounded-2xl sm:p-6'
        }
      >
        <div className="mb-5 flex items-center justify-between gap-3">
          <h2 id={titleId} className="min-w-0 break-words text-lg font-semibold">
            {title}
          </h2>
          <button
            className="flex min-h-11 min-w-11 shrink-0 items-center justify-center rounded-lg hover:bg-slate-800"
            aria-label={closeLabel}
            onClick={onClose}
          >
            <X size={20} />
          </button>
        </div>
        {children}
      </div>
    </div>,
    document.body,
  )
}
