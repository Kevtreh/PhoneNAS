import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Demo from './Demo'
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.restoreAllMocks()
})
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
describe('Matrice finie lecture/retry : 7 rubriques × 3 rôles × 2 langues × 2 thèmes', () => {
  for (const role of ['reader', 'operator', 'admin'])
    for (const english of [false, true])
      for (const theme of ['dark', 'light']) {
        it(`${role} / ${english ? 'EN' : 'FR'} / ${theme}`, () => {
          vi.useFakeTimers()
          const fetch = vi.spyOn(globalThis, 'fetch')
          render(<Demo />)
          if (english) click('Change language')
          click(english ? 'Settings' : 'Paramètres')
          fireEvent.change(screen.getByLabelText(english ? 'Theme' : 'Thème'), {
            target: { value: theme },
          })
          fireEvent.change(screen.getByLabelText(english ? 'Demo role' : 'Rôle de démonstration'), {
            target: { value: role },
          })
          for (const name of english
            ? ['Monitoring', 'Services', 'Files', 'Alerts', 'Security', 'Maintenance', 'Network']
            : [
                'Monitoring',
                'Services',
                'Fichiers',
                'Alertes',
                'Sécurité',
                'Maintenance',
                'Réseau',
              ]) {
            click(name)
            click(english ? 'Simulate a read failure' : 'Simuler un échec de lecture')
            expect(screen.getByRole('alert')).toHaveTextContent(
              english ? 'No data changed' : 'Aucune donnée',
            )
            click(english ? 'Retry reading' : 'Réessayer la lecture')
            expect(
              screen.getByRole('button', {
                name: english ? 'Reload samples' : 'Recharger les échantillons',
              }),
            ).toBeDisabled()
            click(english ? 'Cancel and return to samples' : 'Annuler et revenir aux échantillons')
            act(() => vi.advanceTimersByTime(601))
            expect(screen.queryByRole('alert')).not.toBeInTheDocument()
            click(english ? 'Reload samples' : 'Recharger les échantillons')
            act(() => vi.advanceTimersByTime(600))
            expect(
              screen
                .getAllByText(
                  english
                    ? 'Synthetic samples available. No actual connector used.'
                    : 'Échantillons fictifs disponibles. Aucun connecteur réel utilisé.',
                )
                .filter((element) => !element.closest('[hidden]')),
            ).toHaveLength(1)
          }
          expect(document.documentElement.dataset.demoTheme).toBe(theme)
          expect(fetch).not.toHaveBeenCalled()
        }, 20000)
      }
})
