import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Demo from '../Demo'
import ReportsPanel from '../components/ReportsPanel'
import { createDemoPdf } from '../pdf'
import { captureReport, snapshotJson, snapshotLines, type ReportSource } from './snapshot'
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
const source: ReportSource = {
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
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
describe('Rapport instantané borné et sans données personnelles', () => {
  it('fige une copie fermée et exclut les propriétés non autorisées', () => {
    const input = { ...source, alias: 'private-alias', secret: 'never-export' }
    const snapshot = captureReport(input, 1)
    input.hotspotActive = 0
    expect(snapshot.hotspotActive).toBe(8)
    expect(Object.isFrozen(snapshot)).toBe(true)
    expect(snapshotJson(snapshot)).not.toMatch(/private-alias|never-export|alias|secret/)
    expect(snapshot.cpuMean).not.toBeNull()
    expect(captureReport({ ...source, trafficMb: Infinity, backups: -1 }, 1).trafficMb).toBe(0)
    expect(captureReport({ ...source, backups: -1 }, 1).backups).toBe(0)
  })
  it('produit le même contenu borné FR/EN pour texte et PDF', () => {
    for (const english of [false, true]) {
      const lines = snapshotLines(captureReport(source, 2), english)
      expect(lines.length).toBeLessThanOrEqual(24)
      expect(lines.every((line) => line.length <= 120)).toBe(true)
      const pdf = new TextDecoder().decode(createDemoPdf(lines))
      expect(pdf).toContain('1844 MB')
      expect(pdf).not.toContain('/JavaScript')
      expect(pdf).not.toContain('/URI')
      expect(lines.some((line) => line.includes('#2'))).toBe(true)
    }
  })
  it('garde les compteurs figés jusqu’à actualisation explicite et conserve état entre rubriques', () => {
    render(<Demo />)
    click('Réseau')
    const report = screen.getByRole('region', { name: 'Rapport dynamique fictif' })
    expect(report).toHaveTextContent('Sessions hotspot actives 8/8')
    click('Déconnecter demo-device-1')
    click('Confirmer la simulation')
    expect(report).toHaveTextContent('Sessions hotspot actives 8/8')
    expect(within(report).getByRole('status')).toHaveTextContent('Les compteurs ont changé')
    click('Actualiser l’instantané')
    expect(report).toHaveTextContent('Sessions hotspot actives 7/8')
    expect(report).toHaveTextContent('Instantané figé #2')
    click('Services')
    fireEvent.click(screen.getAllByRole('button', { name: 'Arrêter' })[0])
    click('Réseau')
    expect(report).toHaveTextContent('Services actifs 2/3')
    click('Actualiser l’instantané')
    expect(report).toHaveTextContent('Services actifs 1/3')
    click('Aperçu PDF')
    expect(screen.getByText('Services actifs : 1 / 3')).toBeInTheDocument()
    expect(screen.getByText('Sessions hotspot actives : 7 / 8')).toBeInTheDocument()
  })
  it('compte acquittement/résolution/sauvegarde dans le rapport sans titre ou événement utilisateur', () => {
    render(<Demo />)
    click('Alertes')
    fireEvent.click(screen.getAllByRole('button', { name: 'Acquitter' })[0])
    fireEvent.click(screen.getAllByRole('button', { name: 'Résoudre' })[1])
    click('Sécurité')
    click('Sauvegarder')
    click('Réseau')
    click('Actualiser l’instantané')
    click('Aperçu PDF')
    const dialog = screen.getByRole('dialog')
    expect(dialog).toHaveTextContent('Alertes ouvertes / acquittees / resolues : 0 / 1 / 1')
    expect(dialog).toHaveTextContent('Snapshots configuration fictifs : 4')
    expect(dialog).not.toHaveTextContent('Température batterie élevée')
  })
  it('réutilise le même instantané pour e-mail même si la source change', () => {
    const fetch = vi.spyOn(globalThis, 'fetch')
    const { rerender } = render(<ReportsPanel english onEvent={vi.fn()} source={source} />)
    rerender(<ReportsPanel english onEvent={vi.fn()} source={{ ...source, hotspotActive: 0 }} />)
    click('Simulate email delivery')
    expect(screen.getByRole('dialog')).toHaveTextContent('Frozen snapshot #1')
    expect(screen.getByRole('dialog')).toHaveTextContent('Active hotspot sessions 8/8')
    expect(within(screen.getByRole('dialog')).queryByRole('textbox')).not.toBeInTheDocument()
    click('Confirm simulation')
    expect(fetch).not.toHaveBeenCalled()
  })
})
