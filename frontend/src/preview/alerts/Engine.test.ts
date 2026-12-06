import { describe, expect, it } from 'vitest'
import { initialRuntime, stepRule } from './engine'
import { validRule, type Rule } from './rules'
const rule: Rule = {
  id: 1,
  metric: 'cpu',
  operator: 'ge',
  threshold: 80,
  duration: 10,
  enabled: true,
  severity: 'warning',
  hysteresis: 5,
  cooldown: 60,
}
describe('Moteur de politique fictive, borné et sans horloge réelle', () => {
  it('applique hystérésis sans nouveau déclenchement et cooldown après résolution', () => {
    const opened = stepRule(rule, initialRuntime, 85, 10, 0)
    expect(opened.outcome).toBe('trigger')
    const held = stepRule(rule, opened.runtime, 77, 10, 1)
    expect(held.outcome).toBe('hold')
    expect(stepRule(rule, held.runtime, 75, 10, 2).outcome).toBe('hold')
    const cleared = stepRule(rule, held.runtime, 74, 10, 3)
    expect(cleared.outcome).toBe('clear')
    expect(stepRule(rule, cleared.runtime, 90, 10, 59).outcome).toBe('cooldown')
    expect(stepRule(rule, cleared.runtime, 90, 10, 60).outcome).toBe('trigger')
  })
  it('teste la borne inversée, durée et pause', () => {
    const low = { ...rule, operator: 'le' as const, threshold: 20 }
    expect(stepRule(low, initialRuntime, 10, 9, 0).outcome).toBe('pending')
    const opened = stepRule(low, initialRuntime, 10, 10, 0)
    expect(stepRule(low, opened.runtime, 25, 0, 1).outcome).toBe('hold')
    expect(stepRule(low, opened.runtime, 26, 0, 1).outcome).toBe('clear')
    expect(stepRule({ ...low, enabled: false }, opened.runtime, 10, 10, 1).runtime.active).toBe(
      false,
    )
  })
  it('silence semi-ouvert ne consomme pas le cooldown et ne résout pas un épisode déjà actif', () => {
    const silent = { ...rule, silenceStart: 10, silenceEnd: 20 }
    expect(stepRule(silent, initialRuntime, 90, 10, 10).outcome).toBe('silenced')
    expect(stepRule(silent, initialRuntime, 90, 10, 19).runtime.lastTrigger).toBeNull()
    expect(stepRule(silent, initialRuntime, 90, 10, 20).outcome).toBe('trigger')
    const active = stepRule(silent, initialRuntime, 90, 10, 0)
    expect(stepRule(silent, active.runtime, 90, 10, 12).outcome).toBe('hold')
  })
  it('refuse policy, valeurs et horloges invalides sans modifier runtime', () => {
    const runtime = { ...initialRuntime, lastTime: 4 }
    for (const now of [-1, 3, 1.2, NaN, Infinity, 604801])
      expect(stepRule(rule, runtime, 90, 10, now)).toEqual({ outcome: 'invalid', runtime })
    for (const patch of [
      { cooldown: -1 },
      { cooldown: 86401 },
      { hysteresis: 21 },
      { silenceStart: 20, silenceEnd: 10 },
      { silenceEnd: 604801 },
      { action: 'shell' },
    ])
      expect(validRule({ ...rule, ...patch } as Rule)).toBe(false)
    expect(stepRule(rule, runtime, NaN, 10, 10).runtime).toBe(runtime)
  })
})
