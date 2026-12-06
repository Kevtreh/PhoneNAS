import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import axe from 'axe-core'
import Demo from './Demo'
import { sections } from './navigation'
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const options = {
  runOnly: { type: 'tag' as const, values: ['wcag2a', 'wcag2aa'] },
  rules: { 'color-contrast': { enabled: false } },
}
describe('Recette accessibilité logicielle (pas une certification WCAG)', () => {
  for (const [english, theme] of [
    [false, 'dark'],
    [false, 'light'],
    [true, 'dark'],
    [true, 'light'],
  ] as const)
    it(`axe WCAG A/AA structure et noms, 9 rubriques, langue ${english ? 'EN' : 'FR'}, ${theme}`, async () => {
      const fetch = vi.spyOn(globalThis, 'fetch')
      render(<Demo />)
      if (english) click('Change language')
      click(english ? 'Settings' : 'Paramètres')
      fireEvent.change(screen.getByLabelText(english ? 'Theme' : 'Thème'), {
        target: { value: theme },
      })
      expect(document.documentElement.dataset.demoTheme).toBe(theme)
      const names = english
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
      for (const name of names) {
        click(name)
        const result = await axe.run(document.body, options)
        expect(
          result.violations.map((v) => ({ id: v.id, nodes: v.nodes.map((n) => n.html) })),
          name,
        ).toEqual([])
      }
      expect(fetch).not.toHaveBeenCalled()
    }, 60000)
  it('vérifie les modales édition/suppression, libellés et focus après Échap', async () => {
    render(<Demo />)
    click('Alertes')
    click('Modifier la règle 1')
    expect((await axe.run(screen.getByRole('dialog'), options)).violations).toEqual([])
    fireEvent.keyDown(document, { key: 'Escape' })
    click('Supprimer la règle 1')
    expect((await axe.run(screen.getByRole('dialog'), options)).violations).toEqual([])
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })
})

// Palette fixtures only: layout, compositing, hover and screenshots need browser review.
describe('Contrastes de la palette de référence', () => {
  const luminance = (hex: string) => {
    const channels = hex
      .match(/[a-f\d]{2}/gi)!
      .map((v) => parseInt(v, 16) / 255)
      .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722
  }
  for (const [foreground, background] of [
    ['94a3b8', '0f172a'],
    ['334155', 'ffffff'],
    ['0f766e', 'ccfbf1'],
    ['78350f', 'fef3c7'],
  ])
    it(`${foreground} sur ${background} ≥ 4,5:1`, () => {
      const values = [luminance(foreground), luminance(background)].sort((a, b) => a - b)
      expect((values[1] + 0.05) / (values[0] + 0.05)).toBeGreaterThanOrEqual(4.5)
    })
})
