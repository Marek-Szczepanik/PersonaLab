import { useEffect, useRef, useState } from 'react'
import SummaryTable from './SummaryTable'
import { errorMessage, getSummary } from '../services/api'
import type { LoadedSummary, SummaryDialogProps, SummaryScope } from '../types/SummaryTypes'

/** Modální souhrn analýzy podle modelů a person. */
export default function SummaryDialog({ runId, onClose }: SummaryDialogProps) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [scope, setScope] = useState<SummaryScope>(runId ? 'run' : 'all')
  const [loaded, setLoaded] = useState<LoadedSummary | null>(null)

  useEffect(() => {
    const element = dialog.current
    const previousFocus = document.activeElement
    element?.showModal()
    return () => {
      element?.close()
      if (previousFocus instanceof HTMLElement) previousFocus.focus()
    }
  }, [])

  useEffect(() => {
    let active = true
    getSummary(scope === 'run' ? runId : null)
      .then(summary => { if (active) setLoaded({ scope, summary }) })
      .catch((error: unknown) => { if (active) setLoaded({ scope, error: errorMessage(error) }) })
    return () => { active = false }
  }, [scope, runId])

  const current = loaded?.scope === scope ? loaded : null
  const summary = current?.summary
  return (
    <dialog
      ref={dialog}
      className="persona-dialog summary-dialog"
      aria-labelledby="summary-title"
      onCancel={event => { event.preventDefault(); onClose() }}
    >
      <div className="dialog-heading">
        <h2 id="summary-title">Souhrn analýzy</h2>
        <button type="button" className="close-button" aria-label="Zavřít souhrn" onClick={onClose}>×</button>
      </div>
      <div className="summary-scope" role="group" aria-label="Rozsah souhrnu">
        <button type="button" aria-pressed={scope === 'run'} disabled={!runId} onClick={() => setScope('run')}>Toto porovnání</button>
        <button type="button" aria-pressed={scope === 'all'} onClick={() => setScope('all')}>Všechny výsledky</button>
      </div>
      {!current && <p className="summary-message" role="status">Načítání…</p>}
      {current?.error && <p className="dialog-error" role="alert">{current.error}</p>}
      {summary && summary.answers === 0 && <p className="summary-message">Zatím nejsou uložené žádné hotové odpovědi.</p>}
      {summary && summary.answers > 0 && (
        <>
          <p className="summary-message">Hotových odpovědí: {summary.answers} · porovnání: {summary.runs}</p>
          <SummaryTable title="Modely" rows={summary.by_model} />
          <SummaryTable title="Persony" rows={summary.by_persona} />
          <p className="summary-note">
            Podklady = podobnost odpovědi s předanými úryvky (0 až 1). Persona = kolik z nejbližších úryvků celého indexu patří dané personě.
            Kontroly pravidel jsou jednoduché heuristiky, chyby a přerušené odpovědi se do souhrnu nepočítají.
          </p>
        </>
      )}
    </dialog>
  )
}
