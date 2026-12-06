export type Severity = 'info' | 'warning' | 'critical'
export type Metric = 'cpu' | 'battery-temperature' | 'storage'
export type Operator = 'ge' | 'le'
export type Rule = {
  id: number
  metric: Metric
  operator: Operator
  threshold: number
  duration: number
  severity: Severity
  cooldown?: number
  hysteresis?: number
  silenceStart?: number
  silenceEnd?: number
  action?: 'record' | 'backup'
  enabled: boolean
}
export const metrics: Metric[] = ['cpu', 'battery-temperature', 'storage']
export const operators: Operator[] = ['ge', 'le']
export const severities: Severity[] = ['info', 'warning', 'critical']
export const limit = (metric: Metric) => (metric === 'battery-temperature' ? 80 : 100)
export function validRule(rule: Omit<Rule, 'id' | 'enabled'>): boolean {
  return (
    metrics.includes(rule.metric) &&
    operators.includes(rule.operator) &&
    severities.includes(rule.severity) &&
    Number.isFinite(rule.threshold) &&
    rule.threshold >= 0 &&
    rule.threshold <= limit(rule.metric) &&
    Number.isInteger(rule.duration) &&
    rule.duration >= 0 &&
    rule.duration <= 3600 &&
    Number.isInteger(rule.cooldown ?? 0) &&
    (rule.cooldown ?? 0) >= 0 &&
    (rule.cooldown ?? 0) <= 86400 &&
    Number.isFinite(rule.hysteresis ?? 0) &&
    (rule.hysteresis ?? 0) >= 0 &&
    (rule.hysteresis ?? 0) <= Math.min(rule.threshold, limit(rule.metric) - rule.threshold) &&
    Number.isInteger(rule.silenceStart ?? 0) &&
    Number.isInteger(rule.silenceEnd ?? 0) &&
    (rule.silenceStart ?? 0) >= 0 &&
    (rule.silenceStart ?? 0) <= (rule.silenceEnd ?? 0) &&
    (rule.silenceEnd ?? 0) <= 604800 &&
    (rule.action === undefined || rule.action === 'record' || rule.action === 'backup')
  )
}
/** Manual scenario only: elapsed is a declared sustained duration, not real sensor history. */
export function evaluateRule(
  rule: Rule,
  value: number,
  elapsed: number,
): 'trigger' | 'clear' | 'pending' | 'invalid' | 'paused' {
  if (
    !validRule(rule) ||
    !Number.isFinite(value) ||
    value < 0 ||
    value > limit(rule.metric) ||
    !Number.isInteger(elapsed) ||
    elapsed < 0 ||
    elapsed > 3600
  )
    return 'invalid'
  if (!rule.enabled) return 'paused'
  const match = rule.operator === 'ge' ? value >= rule.threshold : value <= rule.threshold
  if (!match) return 'clear'
  return elapsed >= rule.duration ? 'trigger' : 'pending'
}
export type DemoAlert = {
  id: number
  title: string
  detail: string
  acknowledged: boolean
  resolved: boolean
  severity: Severity
  ruleId?: number
}
