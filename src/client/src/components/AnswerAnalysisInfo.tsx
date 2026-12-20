import type { AnswerAnalysisInfoProps } from '../types/ComparisonTypes'
import { formatNumber, formatShare } from '../utils/formatNumber'

/** Ukáže výsledek automatické analýzy a zvýrazní porušená pravidla. */
export default function AnswerAnalysisInfo({ analysis }: AnswerAnalysisInfoProps) {
  const issues = [
    analysis.over_limit && 'nad limit vět',
    analysis.foreign_script && 'cizí písmo',
    analysis.markdown && 'Markdown',
    analysis.mentions_sources && 'zmiňuje podklady',
    analysis.third_person && 'mluví ve 3. osobě',
  ].filter(issue => typeof issue === 'string')
  return (
    <div className="answer-analysis" aria-label="Analýza odpovědi">
      <span title="Počet vět odpovědi a povolený limit">Věty {analysis.sentences}/{analysis.sentence_limit}</span>
      {analysis.groundedness !== null && (
        <span title="Podobnost odpovědi s předanými úryvky (0 až 1)">Podklady {formatNumber(analysis.groundedness, 2)}</span>
      )}
      {analysis.persona_match !== null && (
        <span title="Podíl nejbližších úryvků v celém indexu, které patří této personě">Persona {formatShare(analysis.persona_match)}</span>
      )}
      {issues.map(issue => <span key={issue} className="answer-issue">{issue}</span>)}
    </div>
  )
}
