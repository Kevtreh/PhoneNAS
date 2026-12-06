import { useEffect, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { X } from 'lucide-react'

// A stack supports nested dialogs without competing traps or premature scroll unlock.
const stack: HTMLDivElement[] = []
let original: { overflow: string; app: HTMLElement | null; inert: boolean } | null = null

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
    const current = panel.current!
    const app = document.querySelector<HTMLElement>('.demo-app')
    if (!stack.length)
      original = { overflow: document.body.style.overflow, app, inert: app?.inert ?? false }
    stack.push(current)
    if (app) app.inert = true
    document.body.style.overflow = 'hidden'
    const top = () => stack[stack.length - 1] === current
    const nodes = () =>
      Array.from(
        current.querySelectorAll<HTMLElement>(
          'button, input, select, textarea, a[href], summary, [tabindex]',
        ),
      ).filter((element) => {
        if (
          element.matches(':disabled, input[type="hidden"]') ||
          element.tabIndex < 0 ||
          element.closest('[hidden], [inert]')
        )
          return false
        for (
          let ancestor: HTMLElement | null = element;
          ancestor;
          ancestor = ancestor.parentElement
        ) {
          const style = window.getComputedStyle(ancestor)
          if (style.display === 'none' || style.visibility === 'hidden') return false
          if (ancestor === current) break
        }
        const details = element.closest('details:not([open])')
        return !details || element === details.querySelector('summary')
      })
    const first = () => nodes()?.[0] ?? panel.current
    first()?.focus()
    const trap = (event: KeyboardEvent) => {
      if (!top()) return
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
      if (top() && !current.contains(event.target as Node)) first()?.focus()
    }
    document.addEventListener('keydown', trap)
    document.addEventListener('focusin', contain)
    return () => {
      const wasTop = top()
      const index = stack.indexOf(current)
      if (index !== -1) stack.splice(index, 1)
      document.removeEventListener('keydown', trap)
      document.removeEventListener('focusin', contain)
      if (!stack.length && original) {
        document.body.style.overflow = original.overflow
        if (original.app) original.app.inert = original.inert
        original = null
      }
      if (wasTop) {
        if (trigger?.isConnected && !trigger.closest('[hidden], [inert]')) trigger.focus()
        else (stack[stack.length - 1] ?? document.getElementById('demo-page-title'))?.focus()
      }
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
