import { Component, type ReactNode } from 'react'
type Props = { english: boolean; active: boolean; children: ReactNode }
/** Unexpected render failures are isolated locally. No stack, error text or telemetry exported. */
export default class SectionBoundary extends Component<Props, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    if (!this.state.failed) return this.props.children
    const en = this.props.english
    return (
      <section
        hidden={!this.props.active}
        className="space-y-4 rounded-xl border border-amber-700 p-5"
        aria-label={en ? 'Section recovery' : 'Récupération de rubrique'}
      >
        <h2>
          {en
            ? 'This mock section could not be displayed'
            : 'Cette rubrique mock n’a pas pu être affichée'}
        </h2>
        <p role="alert">
          {en
            ? 'No actual operation was performed. Retry remounts only this section: its local demo state may reset. Shared session state and other sections remain available.'
            : 'Aucune opération réelle effectuée. Réessayer remonte uniquement cette rubrique : son état mock local peut être réinitialisé. L’état partagé et les autres rubriques restent disponibles.'}
        </p>
        <button
          className="min-h-11 rounded-lg border border-slate-700 px-3 py-2"
          onClick={() => this.setState({ failed: false })}
        >
          {en ? 'Retry this section' : 'Réessayer cette rubrique'}
        </button>
      </section>
    )
  }
}
