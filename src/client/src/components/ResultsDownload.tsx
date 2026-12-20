import { useState } from 'react'
import { downloadResults, errorMessage } from '../services/api'
import type { ResultsDownloadProps } from '../types/ComparisonTypes'

/** Stáhne uložené výsledky aktuálního porovnání jako soubor JSONL. */
export default function ResultsDownload({ runId }: ResultsDownloadProps) {
  const [error, setError] = useState('')

  /** Uloží soubor přes dočasný odkaz, aby chyba backendu zůstala v aplikaci. */
  async function handleClick() {
    setError('')
    try {
      const url = URL.createObjectURL(await downloadResults(runId))
      const link = document.createElement('a')
      link.href = url
      link.download = `personalab_${runId}.jsonl`
      link.click()
      setTimeout(() => URL.revokeObjectURL(url))
    } catch (exception) {
      setError(errorMessage(exception))
    }
  }

  return (
    <span className="results-download">
      {error && <span className="field-error" role="alert">{error}</span>}
      <button type="button" className="toolbar-button" onClick={() => void handleClick()}>Stáhnout výsledky</button>
    </span>
  )
}
