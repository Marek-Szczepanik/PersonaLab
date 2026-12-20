/** Průměry za jeden model nebo personu, podíly jsou v rozsahu 0 až 1. */
export interface SummaryRow {
  name: string
  label: string
  answers: number
  sentences: number | null
  over_limit: number | null
  markdown: number | null
  foreign_script: number | null
  mentions_sources: number | null
  third_person: number | null
  violations: number | null
  groundedness: number | null
  persona_match: number | null
  tokens_per_second: number | null
  first_token_ms: number | null
}

/** Souhrn hotových odpovědí podle modelů a person. */
export interface ResultsSummary {
  runs: number
  answers: number
  by_model: SummaryRow[]
  by_persona: SummaryRow[]
}

/** Rozsah souhrnu: aktuální porovnání, nebo všechny uložené výsledky. */
export type SummaryScope = 'run' | 'all'

/** Načtený souhrn pro jeden rozsah. */
export interface LoadedSummary {
  scope: SummaryScope
  summary?: ResultsSummary
  error?: string
}

/** Dialog se souhrnem, bez ID porovnání nabízí jen všechny výsledky. */
export interface SummaryDialogProps {
  runId: string | null
  onClose: () => void
}

/** Seřazený sloupcový graf jedné metriky, bez max se měřítko řídí nejvyšší hodnotou. */
export interface SummaryChartProps {
  title: string
  hint: string
  rows: SummaryRow[]
  value: (row: SummaryRow) => number | null
  format: (value: number) => string
  max?: number
}

/** Jedna tabulka souhrnu. */
export interface SummaryTableProps {
  title: string
  rows: SummaryRow[]
}
