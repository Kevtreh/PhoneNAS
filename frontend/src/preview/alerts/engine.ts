import { evaluateRule, type Rule } from './rules'
export type Runtime = { active: boolean; lastTrigger: number | null; lastTime: number }
export const initialRuntime: Runtime = { active: false, lastTrigger: null, lastTime: 0 }
export type Outcome =
  'trigger' | 'clear' | 'hold' | 'pending' | 'invalid' | 'paused' | 'silenced' | 'cooldown'
/** Clock is declared in seconds from synthetic T0. Monotonic, bounded, never wall time. */
export function stepRule(
  rule: Rule,
  previous: Runtime,
  value: number,
  sustained: number,
  now: number,
): { outcome: Outcome; runtime: Runtime } {
  const evaluation = evaluateRule(rule, value, sustained)
  if (evaluation === 'invalid' || !Number.isInteger(now) || now < previous.lastTime || now > 604800)
    return { outcome: 'invalid', runtime: previous }
  const runtime = { ...previous, lastTime: now }
  if (evaluation === 'paused') return { outcome: 'paused', runtime: { ...runtime, active: false } }
  if (previous.active) {
    const margin = rule.hysteresis ?? 0
    const clear =
      rule.operator === 'ge' ? value < rule.threshold - margin : value > rule.threshold + margin
    return { outcome: clear ? 'clear' : 'hold', runtime: { ...runtime, active: !clear } }
  }
  if (evaluation !== 'trigger') return { outcome: evaluation, runtime }
  if (now >= (rule.silenceStart ?? 0) && now < (rule.silenceEnd ?? 0))
    return { outcome: 'silenced', runtime }
  if (runtime.lastTrigger !== null && now - runtime.lastTrigger < (rule.cooldown ?? 0))
    return { outcome: 'cooldown', runtime }
  return { outcome: 'trigger', runtime: { ...runtime, active: true, lastTrigger: now } }
}
