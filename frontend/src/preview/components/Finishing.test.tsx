import { Component, useState } from 'react'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import Overlay from './Overlay'
import SectionBoundary from './SectionBoundary'
import ConfirmDialog from './ConfirmDialog'
import AccessProvider from '../access/AccessProvider'
import { useAccess } from '../access/context'
const suppressExpectedRenderError = (event: ErrorEvent) => {
  if (event.error?.message === 'private-detail-not-for-ui') event.preventDefault()
}
beforeEach(() => window.addEventListener('error', suppressExpectedRenderError))
afterEach(() => {
  cleanup()
  window.removeEventListener('error', suppressExpectedRenderError)
  vi.restoreAllMocks()
})
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
function Nested() {
  const [outer, setOuter] = useState(false)
  const [inner, setInner] = useState(false)
  return (
    <>
      <div className="demo-app">
        <button onClick={() => setOuter(true)}>Open</button>
      </div>
      {outer && (
        <Overlay
          title="Outer"
          titleId="outer"
          closeLabel="Close outer"
          onClose={() => setOuter(false)}
        >
          <button onClick={() => setInner(true)}>Open inner</button>
          <textarea aria-label="Notes" />
          <div hidden>
            <button>Hidden</button>
          </div>
        </Overlay>
      )}
      {inner && (
        <Overlay
          title="Inner"
          titleId="inner"
          closeLabel="Close inner"
          onClose={() => setInner(false)}
        >
          <button onClick={() => setOuter(false)}>Remove parent</button>
        </Overlay>
      )}
    </>
  )
}
function Refusal({ onConfirm }: { onConfirm: () => void }) {
  const access = useAccess()
  return (
    <>
      <button onClick={() => access.setRole('reader')}>Downgrade</button>
      <ConfirmDialog
        english={false}
        title="Confirm"
        titleId="confirm"
        action="files.write"
        confirmLabel="Validate"
        onConfirm={onConfirm}
        onCancel={() => {}}
      >
        <p>Summary</p>
      </ConfirmDialog>
    </>
  )
}
class Throwing extends Component<{ fail: boolean }> {
  render() {
    if (this.props.fail) throw new Error('private-detail-not-for-ui')
    return <p>Recovered</p>
  }
}
describe('Finition des contrats communs', () => {
  it('piège Tab avec textarea, exclut hidden, et Échap ne ferme que la modale supérieure', () => {
    render(<Nested />)
    const trigger = screen.getByRole('button', { name: 'Open' })
    trigger.focus()
    fireEvent.click(trigger)
    const notes = screen.getByLabelText('Notes')
    notes.focus()
    fireEvent.keyDown(document, { key: 'Tab' })
    expect(screen.getByRole('button', { name: 'Close outer' })).toHaveFocus()
    click('Open inner')
    expect(screen.getByRole('button', { name: 'Close inner' })).toHaveFocus()
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(screen.queryByRole('dialog', { name: 'Inner' })).not.toBeInTheDocument()
    expect(screen.getByRole('dialog', { name: 'Outer' })).toBeVisible()
    expect(document.body.style.overflow).toBe('hidden')
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(trigger).toHaveFocus()
    expect(document.body.style.overflow).toBe('')
  })
  it('ne déverrouille ni inert ni scroll si le parent est retiré avant son enfant', () => {
    const view = render(<Nested />)
    click('Open')
    click('Open inner')
    click('Remove parent')
    expect(document.body.style.overflow).toBe('hidden')
    expect((document.querySelector('.demo-app') as HTMLElement).inert).toBe(true)
    click('Close inner')
    expect(document.body.style.overflow).toBe('')
    expect((document.querySelector('.demo-app') as HTMLElement).inert).toBe(false)
    view.unmount()
    expect(document.querySelector('.demo-overlay')).toBeNull()
  })
  it('revérifie permission en confirmation, annulation reste libre', () => {
    const confirm = vi.fn()
    render(
      <AccessProvider>
        <Refusal onConfirm={confirm} />
      </AccessProvider>,
    )
    click('Downgrade')
    const validate = screen.getByRole('button', { name: 'Validate' })
    expect(validate).toBeDisabled()
    validate.removeAttribute('disabled')
    fireEvent.click(validate)
    expect(confirm).not.toHaveBeenCalled()
    expect(screen.getByRole('button', { name: 'Annuler' })).toBeEnabled()
  })
  it('isole une erreur de rendu, ne montre aucun détail sensible et permet récupération locale FR/EN', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const fetch = vi.spyOn(globalThis, 'fetch')
    const view = render(
      <>
        <p>Shared session</p>
        <SectionBoundary english={false} active>
          <Throwing fail />
        </SectionBoundary>
      </>,
    )
    const region = screen.getByRole('region', { name: 'Récupération de rubrique' })
    expect(region).not.toHaveTextContent('private-detail')
    expect(screen.getByText('Shared session')).toBeVisible()
    view.rerender(
      <>
        <p>Shared session</p>
        <SectionBoundary english active>
          <Throwing fail={false} />
        </SectionBoundary>
      </>,
    )
    click('Retry this section')
    expect(screen.getByText('Recovered')).toBeVisible()
    expect(fetch).not.toHaveBeenCalled()
  })
  it('garde la réserve explicite sur perte de l’état local et cache une rubrique en erreur inactive', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const view = render(
      <SectionBoundary english={false} active>
        <Throwing fail />
      </SectionBoundary>,
    )
    expect(screen.getByRole('alert')).toHaveTextContent('peut être réinitialisé')
    view.rerender(
      <SectionBoundary english={false} active={false}>
        <Throwing fail />
      </SectionBoundary>,
    )
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(
      within(document.body).queryByRole('button', { name: 'Réessayer cette rubrique' }),
    ).not.toBeInTheDocument()
  })
})
