import { describe, expect, test } from 'vitest'
import { parseEvents } from '../lib/sse'

describe('SSE authentifié : parseur', () => {
  test('ignore commentaires et conserve les fragments', () => {
    const first = parseEvents(': waiting\n\ndata: {"value":')
    expect(first.events).toEqual([])
    const second = parseEvents(first.rest + '42}\n\n')
    expect(second.events).toEqual([{ value: 42 }])
    expect(second.rest).toBe('')
  })
  test('plusieurs mesures et fins de ligne CRLF', () => {
    expect(parseEvents('data: 1\r\n\r\ndata: 2\n\n').events).toEqual([1, 2])
  })
  test('rejette le JSON invalide', () => {
    expect(() => parseEvents('data: broken\n\n')).toThrow()
  })
})
