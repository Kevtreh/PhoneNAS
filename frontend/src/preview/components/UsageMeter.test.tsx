import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'
import UsageMeter from './UsageMeter'
afterEach(cleanup)
it.each([0, 30, 65.625, 82, 100])('fills exactly %s percent of the track', (value) => {
  render(<UsageMeter label="CPU" value={value} />)
  const meter = screen.getByRole('meter', { name: 'CPU' })
  expect(meter).toHaveAttribute('aria-valuenow', String(value))
  expect(meter.firstElementChild).toHaveStyle({ width: `${value}%` })
})
it.each([
  [-10, 0],
  [150, 100],
])('bounds %s to %s', (value, expected) => {
  render(<UsageMeter label="Memory" value={value} />)
  expect(screen.getByRole('meter')).toHaveAttribute('aria-valuenow', String(expected))
})
it.each([null, NaN, Infinity])('does not turn unavailable %s into a zero measurement', (value) => {
  const { container } = render(<UsageMeter label="Battery" value={value} />)
  expect(screen.queryByRole('meter')).not.toBeInTheDocument()
  expect(container.querySelector('.demo-usage-fill')).toBeNull()
})
