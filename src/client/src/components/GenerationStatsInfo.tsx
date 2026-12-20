import type { GenerationStatsInfoProps } from '../types/ComparisonTypes'

/** Převede milisekundy na sekundy s jedním desetinným místem. */
function seconds(ms: number): string {
  return `${(ms / 1000).toLocaleString('cs-CZ', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} s`
}

/** Ukáže celkovou dobu odpovědi a rychlost generování, podrobnosti jsou v popisku. */
export default function GenerationStatsInfo({ stats }: GenerationStatsInfoProps) {
  const details = [
    `Podklady: ${seconds(stats.retrieval_ms)}`,
    stats.first_token_ms !== null && `První token: ${seconds(stats.first_token_ms)}`,
    `Generování: ${seconds(stats.generation_ms)}`,
    stats.load_ms !== null && `Načtení modelu: ${seconds(stats.load_ms)}`,
    stats.prompt_tokens !== null && `Tokeny vstupu: ${stats.prompt_tokens}`,
    stats.output_tokens !== null && `Tokeny odpovědi: ${stats.output_tokens}`,
  ].filter(Boolean).join('\n')
  return (
    <span className="answer-stats" title={details}>
      {seconds(stats.retrieval_ms + stats.generation_ms)}
      {stats.tokens_per_second !== null && ` · ${stats.tokens_per_second.toLocaleString('cs-CZ')} tok/s`}
    </span>
  )
}
