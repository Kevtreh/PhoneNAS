import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import DiagnosticPanel from './DiagnosticPanel'
import { demoDiagnostic } from '../diagnostic'
import Demo from '../Demo'
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})
describe('Diagnostic local et améliorations audit', () => {
  it('ne copie que des données de diagnostic prédéfinies', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    vi.stubGlobal('navigator', { clipboard: { writeText } })
    render(<DiagnosticPanel english={false} />)
    fireEvent.click(screen.getByRole('button', { name: 'Copier le diagnostic' }))
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('copié localement'))
    expect(writeText).toHaveBeenCalledWith(demoDiagnostic(false))
    const data = JSON.parse(demoDiagnostic(false))
    expect(data.backend).toBe('not-connected')
    expect(data.runtimeDependencies).toBe('not-probed')
    expect(Object.keys(data)).toEqual([
      'application',
      'version',
      'mode',
      'locale',
      'storage',
      'backend',
      'router',
      'runtimeDependencies',
      'automaticScheduler',
      'encryptedBackupExecuted',
      'offlineScope',
    ])
  })
  it('prévoit un secours lorsque le presse-papiers refuse la copie', async () => {
    vi.stubGlobal('navigator', {
      clipboard: { writeText: vi.fn().mockRejectedValue(new Error('denied')) },
    })
    render(<DiagnosticPanel english />)
    fireEvent.click(screen.getByRole('button', { name: 'Copy diagnostics' }))
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Copy unavailable'))
    expect(screen.getByRole('textbox')).toHaveValue(demoDiagnostic(true))
    expect(screen.getByRole('button', { name: 'Download diagnostics' })).toBeEnabled()
  })
  it('offre un accès direct au contenu sans traverser la navigation', () => {
    render(<Demo />)
    const link = screen.getByRole('link', { name: 'Aller au contenu' })
    fireEvent.click(link)
    expect(screen.getByRole('main')).toHaveFocus()
  })
  it('borne les alertes de test aux cinquante dernières', () => {
    render(<Demo />)
    fireEvent.click(screen.getByRole('button', { name: 'Alertes' }))
    const trigger = screen.getByRole('button', { name: 'Tester une alerte' })
    for (let i = 0; i < 55; i++) fireEvent.click(trigger)
    expect(screen.getAllByRole('button', { name: 'Acquitter' })).toHaveLength(50)
  })
})
