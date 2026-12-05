import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import ServicesPanel from '../components/ServicesPanel'

afterEach(() => {
  vi.restoreAllMocks()
})

test('opérateur : action nommée après confirmation, sans commande libre', async () => {
  const mutations: string[] = []
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (init?.method === 'POST') {
      mutations.push(String(init.body))
      return new Response(JSON.stringify({ status: 'ok' }))
    }
    if (url.endsWith('/auth/me')) return new Response(JSON.stringify({ role: 'operator' }))
    if (url.endsWith('/events')) return new Response('[]')
    return new Response(
      JSON.stringify({
        stale: false,
        items: [{ name: 'fixture-api', state: 'up', pid: 12, uptime_s: 30, manageable: true }],
      }),
    )
  })
  render(<ServicesPanel token="mock-access" />)
  fireEvent.click(await screen.findByRole('button', { name: 'Redémarrer fixture-api' }))
  await waitFor(() => {
    expect(mutations).toEqual(['{"action":"restart"}'])
  })
  expect(window.confirm).toHaveBeenCalledOnce()
  expect(await screen.findByText(/Action confirmée et auditée/)).toBeInTheDocument()
})

test('lecteur : aucune commande même si le service est gérable', async () => {
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    if (String(input).endsWith('/auth/me')) return new Response('{"role":"reader"}')
    if (String(input).endsWith('/events')) return new Response('[]')
    return new Response(
      JSON.stringify({
        stale: false,
        items: [{ name: 'fixture-api', state: 'up', manageable: true }],
      }),
    )
  })
  render(<ServicesPanel token="mock-access" />)
  expect(await screen.findByText('fixture-api')).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: /Redémarrer/ })).not.toBeInTheDocument()
})
