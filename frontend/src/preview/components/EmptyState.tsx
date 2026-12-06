import type { ReactNode } from 'react'
/** Neutral empty state: not an error, and never presented as a numeric zero metric. */
export default function EmptyState({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-slate-700 p-5 text-sm text-slate-400">
      {children}
    </div>
  )
}
