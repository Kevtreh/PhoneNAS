import { useAccess } from '../access/context'
import { useProtectedState } from '../access/useProtectedState'
import { defaultConfig, type DemoConfig } from '../settings/config'
import type { DemoAlert } from '../alerts/rules'
import { translateKnown } from '../translations'
import { useEffect, useState } from 'react'
import { sections, type Section } from '../navigation'
const graph = Array.from(
  { length: 48 },
  (_, i) => 23 + Math.sin(i * 0.65) * 13 + Math.cos(i * 1.7) * 7,
)

export function useDemoState() {
  const access = useAccess()
  const [section, setSection] = useState<Section>('Vue d’ensemble')
  const [english, setEnglish] = useState(false)
  const [preferences, setPreferences] = useState<DemoConfig>(defaultConfig)
  const config: DemoConfig = { ...preferences, language: english ? 'en' : 'fr' }
  function applyConfig(value: DemoConfig) {
    const restricted =
      value.intervalSeconds !== preferences.intervalSeconds ||
      value.retentionDays !== preferences.retentionDays ||
      JSON.stringify(value.channels) !== JSON.stringify(preferences.channels)
    if (restricted && !access.require('settings.configure')) return
    setPreferences(value)
    setEnglish(value.language === 'en')
  }
  useEffect(() => {
    document.documentElement.dataset.demoTheme = preferences.theme
    return () => {
      delete document.documentElement.dataset.demoTheme
    }
  }, [preferences.theme])
  const [notice, setNotice] = useState('')
  const [tick, setTick] = useState(0)
  const [services, setServices] = useProtectedState('services.control', [
    { name: 'phonenas-api', running: true },
    { name: 'nginx', running: true },
    { name: 'rsync-backup', running: false },
  ])
  const [alerts, setAlerts] = useProtectedState<DemoAlert[]>('alerts.respond', [
    {
      id: 1,
      severity: 'warning',
      resolved: false,
      title: 'Température batterie élevée',
      detail: '41,2 °C · seuil 40 °C · il y a 12 min',
      acknowledged: false,
    },
    {
      id: 2,
      severity: 'info',
      resolved: false,
      title: 'Sauvegarde terminée',
      detail: 'Configuration + SQLite · il y a 2 h',
      acknowledged: false,
    },
  ])
  const [extraPort, setExtraPort] = useProtectedState('security.manage', false)
  const [totp, setTotp] = useProtectedState('security.manage', true)
  const [sessionActive, setSessionActive] = useProtectedState('security.manage', true)
  const [backups, setBackups] = useProtectedState('maintenance.execute', 3)
  const [maintenance, setMaintenance] = useProtectedState('maintenance.execute', false)
  const [profile, setProfile] = useProtectedState('maintenance.configure', 'Équilibré')
  const [cpuBudget, setCpuBudget] = useProtectedState('maintenance.configure', 100)
  const [online, setOnline] = useState(navigator.onLine)
  const [events, setEvents] = useState([
    'Connexion à la démonstration',
    'Sauvegarde simulée vérifiée',
  ])
  const localize = (value: string) => translateKnown(value, english)
  useEffect(() => {
    document.documentElement.lang = english ? 'en' : 'fr'
    document.title = english ? 'PhoneNAS — isolated demo' : 'PhoneNAS — démonstration isolée'
  }, [english])
  const t = (fr: string, en: string) => (english ? en : fr)
  function act(message: string) {
    setNotice(message)
    setEvents((previous) => [message, ...previous].slice(0, 12))
  }
  function runHeavy(action: () => void) {
    if (!access.require('maintenance.execute')) return
    if (maintenance) {
      act(
        t(
          'Maintenance active : opération lourde simulée bloquée',
          'Maintenance active: simulated heavy operation blocked',
        ),
      )
      return
    }
    action()
  }
  useEffect(() => {
    const timer = window.setInterval(
      () => setTick((value) => value + 1),
      preferences.intervalSeconds * 1000,
    )
    const update = () => setOnline(navigator.onLine)
    window.addEventListener('online', update)
    window.addEventListener('offline', update)
    return () => {
      window.clearInterval(timer)
      window.removeEventListener('online', update)
      window.removeEventListener('offline', update)
    }
  }, [preferences.intervalSeconds])
  function download(name: string, content: string, type = 'text/plain') {
    const url = URL.createObjectURL(new Blob([content], { type }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = name
    anchor.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    act(t('Export fictif téléchargé', 'Synthetic export downloaded'))
  }
  const labels = english
    ? [
        'Overview',
        'Monitoring',
        'Services',
        'Files',
        'Alerts',
        'Security',
        'Network',
        'Maintenance',
        'Settings',
      ]
    : sections
  const card = 'min-w-0 rounded-2xl border border-slate-800 bg-slate-900/70 p-5'
  const button =
    'min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm hover:border-teal-400 hover:bg-slate-800 disabled:opacity-40'
  const cpu = Math.min(cpuBudget, Math.round(graph[tick % graph.length]))
  return {
    access,
    config,
    applyConfig,
    graph,
    section,
    setSection,
    english,
    setEnglish,
    notice: localize(notice),
    localize,
    setNotice,
    tick,
    services,
    setServices,
    alerts,
    setAlerts,
    extraPort,
    setExtraPort,
    totp,
    setTotp,
    sessionActive,
    setSessionActive,
    backups,
    setBackups,
    maintenance,
    runHeavy,
    setMaintenance,
    profile,
    setProfile,
    cpuBudget,
    setCpuBudget,
    online,
    events,
    t,
    act,
    download,
    labels,
    card,
    button,
    cpu,
  }
}
export type DemoState = ReturnType<typeof useDemoState>
