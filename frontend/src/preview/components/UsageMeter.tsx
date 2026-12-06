/** A bounded capacity gauge, not task completion. Unknown is never reported as zero. */
export default function UsageMeter({ label, value }: { label: string; value: number | null }) {
  const percentage =
    value !== null && Number.isFinite(value) ? Math.min(100, Math.max(0, value)) : null
  return percentage === null ? (
    <div className="demo-usage-track my-4 h-2.5 rounded-full" aria-label={label} />
  ) : (
    <div
      className="demo-usage-track my-4 h-2.5 overflow-hidden rounded-full"
      role="meter"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={percentage}
      aria-valuetext={`${Math.round(percentage * 10) / 10} %`}
    >
      <div className="demo-usage-fill h-full rounded-full" style={{ width: `${percentage}%` }} />
    </div>
  )
}
