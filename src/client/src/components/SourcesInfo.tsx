import type { SourcesInfoProps } from '../types/ComparisonTypes'

/** Skloní slovo soubor podle počtu. */
function filesLabel(count: number): string {
  const noun = count === 1 ? 'soubor' : count >= 2 && count <= 4 ? 'soubory' : 'souborů'
  return `${count} ${noun}`
}

/** Ukáže podklady předané modelu. */
export default function SourcesInfo({ context, anonymous }: SourcesInfoProps) {
  if (context.mode === 'none') return <span className="answer-sources">Bez podkladů</span>
  if (anonymous) return <span className="answer-sources">Podklady: {filesLabel(context.sources.length)}</span>
  return (
    <details className="answer-sources">
      <summary>Podklady ({context.sources.length})</summary>
      <ul>{context.sources.map(source => <li key={source}>{source}</li>)}</ul>
    </details>
  )
}
