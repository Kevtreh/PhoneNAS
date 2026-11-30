import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'

import App from '../App'

test("la page dashboard s'affiche avec le titre PhoneNAS", () => {
  render(
    <MemoryRouter initialEntries={['/dashboard']}>
      <App />
    </MemoryRouter>,
  )
  expect(screen.getByRole('heading', { name: /phonenas/i })).toBeInTheDocument()
})
