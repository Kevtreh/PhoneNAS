import { useAccess } from '../access/context'
import { useProtectedState } from '../access/useProtectedState'
import { useRef, useState } from 'react'
export type HotspotTab = 'sessions' | 'vouchers' | 'subscribers'
export type Profile = '1' | '5' | '10'
export type Duration = '1h' | '24h' | '7d'
export type HotspotAction = { kind: 'disconnect' | 'revoke' | 'subscriber'; id: number }
const profiles: Profile[] = ['1', '5', '10']
const durations: Duration[] = ['1h', '24h', '7d']
export function useHotspot() {
  const access = useAccess()
  const [sessions, setSessions] = useProtectedState(
    'network.manage',
    Array.from({ length: 8 }, (_, i) => ({
      id: i + 1,
      subscriber: (i % 3) + 1,
      device: `demo-device-${i + 1}`,
      ip: `192.0.2.${i + 10}`,
      megabytes: Math.round(80 + i * 43),
      active: true,
    })),
  )
  const [subscribers, setSubscribers] = useProtectedState('network.manage', [
    { id: 1, alias: 'demo-alex', enabled: true },
    { id: 2, alias: 'demo-sam', enabled: true },
    { id: 3, alias: 'demo-team', enabled: true },
  ])
  const [vouchers, setVouchers] = useProtectedState('network.manage', [
    {
      id: 1,
      code: 'DEMO-0001',
      duration: '24h' as Duration,
      profile: '5' as Profile,
      revoked: false,
    },
  ])
  const [tab, setTab] = useState<HotspotTab>('sessions')
  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('all')
  const [action, setAction] = useState<HotspotAction | null>(null)
  const [creating, setCreating] = useState<'voucher' | 'subscriber' | null>(null)
  const [alias, setAlias] = useState('')
  const [profile, setProfile] = useState<Profile>('5')
  const [duration, setDuration] = useState<Duration>('24h')
  const voucherId = useRef(2),
    subscriberId = useRef(4)
  const aliasError =
    !/^demo-[a-z0-9-]{2,20}$/.test(alias) || subscribers.some((row) => row.alias === alias)
  const switchTab = (value: HotspotTab) => {
    setTab(value)
    setQuery('')
    setStatus('all')
  }
  function create() {
    if (!access.require('network.manage')) return false
    if (creating === 'voucher') {
      if (vouchers.length >= 20 || !profiles.includes(profile) || !durations.includes(duration))
        return false
      const id = voucherId.current++
      setVouchers((rows) => [
        { id, code: `DEMO-${String(id).padStart(4, '0')}`, duration, profile, revoked: false },
        ...rows,
      ])
    } else if (creating === 'subscriber') {
      if (aliasError || subscribers.length >= 20) return false
      const id = subscriberId.current++
      setSubscribers((rows) => [...rows, { id, alias, enabled: true }])
      setAlias('')
    } else return false
    setCreating(null)
    return true
  }
  function confirm() {
    if (!access.require('network.manage')) return false
    if (!action) return false
    if (action.kind === 'disconnect')
      setSessions((rows) =>
        rows.map((row) => (row.id === action.id ? { ...row, active: false } : row)),
      )
    if (action.kind === 'revoke')
      setVouchers((rows) =>
        rows.map((row) => (row.id === action.id ? { ...row, revoked: true } : row)),
      )
    if (action.kind === 'subscriber') {
      const current = subscribers.find((row) => row.id === action.id)
      if (!current) return false
      setSubscribers((rows) =>
        rows.map((row) => (row.id === action.id ? { ...row, enabled: !row.enabled } : row)),
      )
      if (current.enabled)
        setSessions((rows) =>
          rows.map((row) => (row.subscriber === action.id ? { ...row, active: false } : row)),
        )
    }
    setAction(null)
    return true
  }
  const matches = (text: string) => text.toLowerCase().includes(query.toLowerCase().trim())
  const filteredSessions = sessions.filter(
    (row) =>
      matches(
        `${row.device} ${row.ip} ${subscribers.find((s) => s.id === row.subscriber)?.alias}`,
      ) &&
      (status === 'all' || (status === 'active') === row.active),
  )
  const filteredVouchers = vouchers.filter(
    (row) => matches(row.code) && (status === 'all' || (status === 'active') === !row.revoked),
  )
  const filteredSubscribers = subscribers.filter(
    (row) => matches(row.alias) && (status === 'all' || (status === 'active') === row.enabled),
  )
  return {
    sessions,
    subscribers,
    vouchers,
    tab,
    switchTab,
    query,
    setQuery,
    status,
    setStatus,
    action,
    setAction,
    creating,
    setCreating,
    alias,
    setAlias,
    aliasError,
    profile,
    setProfile,
    duration,
    setDuration,
    create,
    confirm,
    filteredSessions,
    filteredVouchers,
    filteredSubscribers,
    profiles,
    durations,
  }
}
