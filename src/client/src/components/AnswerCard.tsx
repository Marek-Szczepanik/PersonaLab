import AnswerAnalysisInfo from './AnswerAnalysisInfo'
import AnswerText from './AnswerText'
import GenerationStatsInfo from './GenerationStatsInfo'
import SourcesInfo from './SourcesInfo'
import type { AnswerCardProps, ComparisonStatus } from '../types/ComparisonTypes'

/** České popisky průběžného stavu jedné buňky. */
const statusLabels: Record<ComparisonStatus, string> = {
  waiting: 'Čeká',
  generating: 'Přemýšlí',
  done: 'Hotovo',
  error: 'Chyba',
  skipped: 'Přeskočeno',
  cancelled: 'Zastaveno',
}

/** Zobrazuje stav konkrétní kombinace, použité podklady a odpověď nebo chybu. */
export default function AnswerCard({ result, onSkip }: AnswerCardProps) {
  return (
    <article className={`answer-card${result ? ' has-result' : ''}`} aria-label="Odpověď modelu" aria-busy={result?.status === 'generating'}>
      {result ? (
        <>
          <div className="answer-header">
            <div className="answer-meta">
              <span className={`answer-status status-${result.status}`} role="status">{statusLabels[result.status]}</span>
              {result.context && <SourcesInfo context={result.context} />}
              {result.stats && <GenerationStatsInfo stats={result.stats} />}
            </div>
            {result.status === 'generating' && <button type="button" className="text-button" onClick={onSkip}>Přeskočit</button>}
          </div>
          {result.context?.warning && <p className="answer-warning">{result.context.warning}</p>}
          {result.text && <AnswerText text={result.text} />}
          {result.analysis && <AnswerAnalysisInfo analysis={result.analysis} />}
          {result.status === 'error' && <p className="answer-error" role="alert">{result.error}</p>}
        </>
      ) : <span>Bez odpovědi</span>}
    </article>
  )
}
