import {
  act,
  cleanup,
  fireEvent,
  render,
  renderHook,
  screen,
  waitFor,
} from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defaultConfig, exportDemoConfig, parseDemoConfig } from './config'
import Demo from '../Demo'
import { useDemoState } from '../hooks/useDemoState'
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.useRealTimers()
})
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const upload = (text: string, size?: number) => {
  const file = new File([text], 'config.json', { type: 'application/json' })
  Object.defineProperty(file, 'text', { value: () => Promise.resolve(text) })
  if (size !== undefined) Object.defineProperty(file, 'size', { value: size })
  fireEvent.change(screen.getByLabelText('Fichier de configuration JSON'), {
    target: { files: [file] },
  })
}
describe('Configuration démo fermée', () => {
  it('accepte un aller-retour des seules préférences autorisées', () => {
    expect(parseDemoConfig(exportDemoConfig(defaultConfig))).toEqual(defaultConfig)
    expect(Object.keys(JSON.parse(exportDemoConfig(defaultConfig)))).toHaveLength(6)
  })
  it('refuse clés inconnues, secrets, types incorrects et versions non gérées', () => {
    for (const data of [
      null,
      [],
      { ...defaultConfig, token: 'secret' },
      { ...defaultConfig, version: 2 },
      { ...defaultConfig, intervalSeconds: '5' },
      { ...defaultConfig, retentionDays: 0 },
      { ...defaultConfig, theme: 'auto' },
      { ...defaultConfig, channels: ['email', 'email'] },
      { ...defaultConfig, channels: ['webhook'] },
    ])
      expect(() => parseDemoConfig(JSON.stringify(data))).toThrow()
    expect(() => parseDemoConfig('{"__proto__":{}}')).toThrow()
    expect(() => parseDemoConfig('x'.repeat(4097))).toThrow()
  })
  it('prévisualise puis applique un import seulement après confirmation', async () => {
    const fetch = vi.spyOn(globalThis, 'fetch')
    render(<Demo />)
    click('Paramètres')
    const text = JSON.stringify({
      ...defaultConfig,
      theme: 'light',
      language: 'en',
      intervalSeconds: 30,
    })
    upload(text)
    await screen.findByRole('dialog')
    expect(document.documentElement.dataset.demoTheme).toBe('dark')
    click('Annuler')
    expect(document.documentElement.dataset.demoTheme).toBe('dark')
    upload(text)
    await screen.findByRole('dialog')
    click('Appliquer les préférences')
    expect(document.documentElement.dataset.demoTheme).toBe('light')
    expect(screen.getByRole('combobox', { name: 'Language' })).toHaveValue('en')
    expect(screen.getByRole('combobox', { name: 'Synthetic graph refresh' })).toHaveValue('30')
    expect(fetch).not.toHaveBeenCalled()
  })
  it('refuse un fichier trop gros ou invalide sans appliquer de valeur', async () => {
    render(<Demo />)
    click('Paramètres')
    upload(JSON.stringify({ ...defaultConfig, theme: 'light', apiKey: 'bad' }))
    await screen.findByRole('alert')
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(document.documentElement.dataset.demoTheme).toBe('dark')
    upload('{}', 4097)
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Import refusé'))
  })
  it('change le thème des overlays via le scope document et réinitialise après confirmation', async () => {
    const { unmount } = render(<Demo />)
    click('Paramètres')
    fireEvent.change(screen.getByLabelText('Thème'), { target: { value: 'light' } })
    click('Réinitialiser les préférences')
    expect(document.documentElement.dataset.demoTheme).toBe('light')
    expect(screen.getByRole('dialog').closest('.demo-overlay')).toBeInTheDocument()
    click('Appliquer les préférences')
    expect(document.documentElement.dataset.demoTheme).toBe('dark')
    unmount()
    expect(document.documentElement.dataset.demoTheme).toBeUndefined()
  })
  it('remplace le timer du graphe sans cumuler les intervalles', () => {
    vi.useFakeTimers()
    const { result } = renderHook(() => useDemoState())
    act(() => vi.advanceTimersByTime(5000))
    expect(result.current.tick).toBe(1)
    act(() => result.current.applyConfig({ ...defaultConfig, intervalSeconds: 30 }))
    act(() => vi.advanceTimersByTime(29000))
    expect(result.current.tick).toBe(1)
    act(() => vi.advanceTimersByTime(1000))
    expect(result.current.tick).toBe(2)
  })
})
