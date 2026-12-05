export const metrics = {
  cpu: { fr: 'Processeur', en: 'CPU', unit: '%', max: 100 },
  memory: { fr: 'Mémoire utilisée', en: 'Used memory', unit: '%', max: 100 },
  storage: { fr: 'Stockage utilisé', en: 'Used storage', unit: '%', max: 100 },
  battery: { fr: 'Niveau de batterie', en: 'Battery level', unit: '%', max: 100 },
  temperature: { fr: 'Température batterie', en: 'Battery temperature', unit: '°C', max: 60 },
  download: { fr: 'Débit descendant', en: 'Download rate', unit: 'Mb/s', max: 100 },
} as const
export type Metric = keyof typeof metrics
export const periods = { '1h': 3600, '24h': 86400, '7d': 604800, '30d': 2592000 } as const
export type Period = keyof typeof periods
export type Point = { index: number; offsetSeconds: number; value: number | null }
export function sampleSeries(metric: Metric, period: Period, missing = false): Point[] {
  if (
    !Object.prototype.hasOwnProperty.call(metrics, metric) ||
    !Object.prototype.hasOwnProperty.call(periods, period)
  )
    return []
  const seed = Object.keys(metrics).indexOf(metric) + Object.keys(periods).indexOf(period) * 2
  return Array.from({ length: 48 }, (_, index) => {
    const wave = Math.sin(index * 0.37 + seed) + Math.cos(index * 0.69 + seed / 3)
    const value =
      metric === 'storage'
        ? 60 + index * 0.14 + seed * 0.1
        : metric === 'battery'
          ? 88 - index * 0.16 + wave
          : metric === 'temperature'
            ? 36 + wave * 2
            : metric === 'memory'
              ? 30 + wave * 4
              : metric === 'download'
                ? 48 + wave * 15
                : 32 + wave * 13
    return {
      index,
      offsetSeconds: -periods[period] + Math.round((index * periods[period]) / 47),
      value:
        missing || (metric === 'temperature' && index % 13 === 6)
          ? null
          : Math.round(Math.min(metrics[metric].max, Math.max(0, value)) * 10) / 10,
    }
  })
}
export function summarize(points: Point[]) {
  const values = points.flatMap((point) => (point.value === null ? [] : [point.value]))
  return {
    available: values.length,
    missing: points.length - values.length,
    min: values.length ? Math.min(...values) : null,
    max: values.length ? Math.max(...values) : null,
    mean: values.length
      ? Math.round((values.reduce((sum, value) => sum + value, 0) / values.length) * 10) / 10
      : null,
  }
}
/** Split at gaps rather than drawing fictitious interpolated sensor data. */
export function segments(points: Point[]): Point[][] {
  const result: Point[][] = []
  let current: Point[] = []
  for (const point of points) {
    if (point.value === null) {
      if (current.length) result.push(current)
      current = []
    } else current.push(point)
  }
  if (current.length) result.push(current)
  return result
}
export function seriesCsv(metric: Metric, period: Period, points: Point[]): string {
  return [
    'mode,metric,period,offset_seconds,value,availability',
    ...points.map(
      (point) =>
        `synthetic,${metric},${period},${point.offsetSeconds},${point.value ?? ''},${point.value === null ? 'unavailable' : 'available'}`,
    ),
  ].join('\n')
}
