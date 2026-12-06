import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'
import MetricChart from './MetricChart'
afterEach(cleanup)
const props = { max: 100, unit: '%', label: 'CPU', startLabel: 'Sample 1', endLabel: 'Sample 48' }
it('keeps the 0–100 scale inside the plot and labels its units', () => {
  const { container } = render(
    <MetricChart
      {...props}
      points={[
        { index: 0, offsetSeconds: 0, value: 0 },
        { index: 1, offsetSeconds: 1, value: 100 },
      ]}
    />,
  )
  expect(container.querySelector('polyline')).toHaveAttribute('points', '66,184 618,28')
  expect(screen.getByText('100')).toBeInTheDocument()
  expect(screen.getByText('%', { selector: 'text' })).toBeInTheDocument()
})
it('does not bridge missing values and uses distinct fill ids per chart', () => {
  const points = [
    { index: 0, offsetSeconds: 0, value: 10 },
    { index: 1, offsetSeconds: 1, value: null },
    { index: 2, offsetSeconds: 2, value: 20 },
  ]
  const { container } = render(
    <>
      <MetricChart {...props} points={points} />
      <MetricChart {...props} points={points} />
    </>,
  )
  expect(container.querySelectorAll('polyline')).toHaveLength(4)
  const ids = [...container.querySelectorAll('linearGradient')].map((el) => el.id)
  expect(new Set(ids).size).toBe(2)
  expect(container.innerHTML).not.toContain('NaN')
})
