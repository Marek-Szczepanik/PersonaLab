import type { SourcesInfoProps } from '../types/ComparisonTypes'

/** Ukáže podklady předané modelu. */
export default function SourcesInfo({ context }: SourcesInfoProps) {
  if (context.mode === 'none') return <span className="answer-sources">Bez podkladů</span>
  return (
    <details className="answer-sources">
      <summary>Podklady ({context.sources.length})</summary>
      <ul>{context.sources.map(source => <li key={source}>{source}</li>)}</ul>
    </details>
  )
}
