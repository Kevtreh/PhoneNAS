import { useId } from 'react'
import { segments, type Point } from '../monitoring/series'

/** Fixed zero baseline, explicit units and discontinuities; no smoothing of missing data. */
export default function MetricChart({
  points,
  max,
  unit,
  label,
  startLabel,
  endLabel,
}: {
  points: Point[]
  max: number
  unit: string
  label: string
  startLabel: string
  endLabel: string
}) {
  const id = useId().replaceAll(':', '')
  const x = (index: number) =>
    66 +
    ((index - (points[0]?.index ?? 0)) * 552) /
      Math.max(1, (points.at(-1)?.index ?? 0) - (points[0]?.index ?? 0))
  const y = (value: number) => 184 - (Math.min(max, Math.max(0, value)) / max) * 156
  return (
    <div
      className="demo-metric-chart my-5 overflow-x-auto rounded-xl border border-slate-700 p-2"
      role="region"
      aria-label={label}
      tabIndex={0}
    >
      <svg viewBox="0 0 640 232" role="img" aria-label={label} className="w-full min-w-[360px]">
        <title>
          {label} · {unit}
        </title>
        <desc>
          {startLabel} → {endLabel}. {unit}. 0–{max}.
        </desc>
        <defs>
          <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="currentColor" stopOpacity="0.16" />
            <stop offset="100%" stopColor="currentColor" stopOpacity="0.02" />
          </linearGradient>
        </defs>
        {[0, 0.25, 0.5, 0.75, 1].map((ratio) => (
          <g key={ratio} className="demo-chart-axis">
            <line
              x1="66"
              x2="618"
              y1={y(max * ratio)}
              y2={y(max * ratio)}
              stroke="currentColor"
              strokeOpacity=".25"
              strokeDasharray={ratio ? '3 5' : undefined}
              vectorEffect="non-scaling-stroke"
            />
            <text x="56" y={y(max * ratio) + 4} textAnchor="end" fill="currentColor" fontSize="12">
              {Number((max * ratio).toFixed(2))}
            </text>
          </g>
        ))}
        <text x="66" y="16" className="demo-chart-axis" fill="currentColor" fontSize="12">
          {unit}
        </text>
        {segments(points).map((group, index) => (
          <g key={index} className="demo-chart-series">
            <path
              d={`M${x(group[0].index)},184 ${group.map((p) => `L${x(p.index)},${y(p.value!)}`).join(' ')} L${x(group.at(-1)!.index)},184Z`}
              fill={`url(#${id})`}
            />
            <polyline
              points={group.map((p) => `${x(p.index)},${y(p.value!)}`).join(' ')}
              fill="none"
              stroke="currentColor"
              strokeWidth="2.5"
              strokeLinejoin="round"
              strokeLinecap="round"
              vectorEffect="non-scaling-stroke"
            />
            {group.map((point) => (
              <circle
                key={point.index}
                cx={x(point.index)}
                cy={y(point.value!)}
                r={points.length <= 24 || group.length === 1 ? 3 : 1.8}
                fill="currentColor"
              >
                <title>
                  {point.offsetSeconds} s · {point.value} {unit}
                </title>
              </circle>
            ))}
          </g>
        ))}
        <g className="demo-chart-axis" fill="currentColor" fontSize="12">
          <text x="66" y="216">
            {startLabel}
          </text>
          <text x="618" y="216" textAnchor="end">
            {endLabel}
          </text>
        </g>
      </svg>
    </div>
  )
}
