import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createDemoPdf, reportLines } from './pdf'
import Demo from './Demo'
import ReportsPanel from './components/ReportsPanel'
import FileWorkspace from './files/FileWorkspace'
import PwaPanel from './components/PwaPanel'

const reportSource = {
  servicesRunning: 2,
  servicesTotal: 3,
  alertsOpen: 2,
  alertsAcknowledged: 0,
  alertsResolved: 0,
  criticalOpen: 0,
  backups: 3,
  maintenance: false,
  hotspotActive: 8,
  hotspotTotal: 8,
  subscribersActive: 3,
  vouchersAvailable: 1,
  trafficMb: 1844,
}

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})
function urls() {
  Object.defineProperty(URL, 'createObjectURL', {
    value: vi.fn(() => 'blob:demo-pdf'),
    configurable: true,
    writable: true,
  })
  Object.defineProperty(URL, 'revokeObjectURL', {
    value: vi.fn(),
    configurable: true,
    writable: true,
  })
}
describe('PDF et traductions de démonstration', () => {
  it('génère un PDF borné avec offsets xref exacts', () => {
    const bytes = createDemoPdf(reportLines(true))
    const text = new TextDecoder().decode(bytes)
    expect(text.startsWith('%PDF-1.4')).toBe(true)
    const xref = Number(text.match(/startxref\n(\d+)/)?.[1])
    expect(text.slice(xref, xref + 4)).toBe('xref')
    const offsets = [...text.matchAll(/(\d{10}) 00000 n/g)].map((match) => Number(match[1]))
    offsets.forEach((offset, i) => expect(text.slice(offset, offset + 7)).toBe(`${i + 1} 0 obj`))
    expect(text).not.toContain('/JavaScript')
    expect(text).not.toContain('/URI')
    expect(() => createDemoPdf(Array(25).fill('test'))).toThrow()
    expect(() => createDemoPdf(['x'.repeat(121)])).toThrow()
  })
  it('ouvre un aperçu PDF local et libère son URL', () => {
    urls()
    render(<ReportsPanel english={false} onEvent={vi.fn()} source={reportSource} />)
    fireEvent.click(screen.getByRole('button', { name: 'Aperçu PDF' }))
    expect(screen.getByTitle('Aperçu du PDF fictif')).toHaveAttribute('src', 'blob:demo-pdf')
    expect(screen.getByText('Services actifs : 2 / 3')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Fermer la fenêtre' }))
    expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:demo-pdf')
  })
  it('simule e-mail sans saisie ni envoi réseau', () => {
    const network = vi.spyOn(globalThis, 'fetch')
    const event = vi.fn()
    render(<ReportsPanel english onEvent={event} source={reportSource} />)
    fireEvent.click(screen.getByRole('button', { name: 'Simulate email delivery' }))
    expect(screen.getByRole('dialog')).toHaveTextContent('demo@example.invalid')
    expect(within(screen.getByRole('dialog')).queryByRole('textbox')).not.toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Confirm simulation' }))
    expect(event).toHaveBeenCalledWith('Simulated delivery complete: no email sent')
    expect(network).not.toHaveBeenCalled()
  })
  it('traduit fichiers, alertes initiales, historique et lang HTML', () => {
    render(<Demo />)
    fireEvent.click(screen.getByRole('button', { name: 'Change language' }))
    expect(document.documentElement.lang).toBe('en')
    expect(screen.getByText('Signed in to demo')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Alerts' }))
    expect(screen.getByText('Battery temperature high')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Files' }))
    expect(screen.getByText('Welcome.txt')).toBeInTheDocument()
    expect(screen.queryByText('Bienvenue.txt')).not.toBeInTheDocument()
  })
  it('prévisualise le fichier PDF synthétique depuis Documents', () => {
    urls()
    render(<FileWorkspace english onEvent={vi.fn()} />)
    fireEvent.click(screen.getByRole('button', { name: /Documents 3 items/ }))
    fireEvent.click(screen.getByRole('button', { name: /Demo-report.pdf 1.6 KB/ }))
    expect(screen.getByTitle('Synthetic PDF preview')).toBeInTheDocument()
  })
})
describe('Installation progressive', () => {
  it('explique les limites sans prétendre être installé', () => {
    render(<PwaPanel english={false} />)
    fireEvent.click(screen.getByRole('button', { name: 'Aide installation' }))
    expect(screen.getByText(/Safari iOS/)).toHaveTextContent('réinitialisées au rechargement')
  })
  it('utilise uniquement le prompt du navigateur déclenché par clic', async () => {
    const prompt = vi.fn().mockResolvedValue(undefined)
    render(<PwaPanel english />)
    const event = new Event('beforeinstallprompt', { cancelable: true })
    Object.assign(event, { prompt, userChoice: Promise.resolve({ outcome: 'dismissed' }) })
    fireEvent(window, event)
    expect(prompt).not.toHaveBeenCalled()
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Install demo' }))
    })
    await vi.waitFor(() => expect(prompt).toHaveBeenCalledOnce())
  })
})
