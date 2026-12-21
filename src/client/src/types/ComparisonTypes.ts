import type { Model, ModelDetails } from './ModelTypes'
import type { Persona } from './PersonaTypes'

/** Průběžný stav jedné kombinace persony a modelu. */
export type ComparisonStatus = 'waiting' | 'generating' | 'done' | 'error' | 'skipped' | 'cancelled'

/** Ovládání aktuálního běhu a právě aktivního volání modelu. */
export interface ComparisonRun {
  controller: AbortController | null
  personaId: string | null
  model: Model | null
  stopped: boolean
}

/** Stav a ovládání porovnání z hooku useComparison. */
export interface ComparisonController {
  results: ComparisonResults
  runId: string | null
  comparing: boolean
  start: (question: string, personas: Persona[], models: Model[]) => Promise<void>
  stop: () => void
  skip: (personaId: string, model: Model) => void
  clear: () => void
}

/** Podklady předané modelu. */
export interface RetrievalContext {
  mode: 'documents' | 'none'
  sources: string[]
  warning?: string
}

/** Časy v milisekundách a počty tokenů jedné odpovědi. */
export interface GenerationStats {
  retrieval_ms: number
  first_token_ms: number | null
  generation_ms: number
  load_ms: number | null
  prompt_tokens: number | null
  output_tokens: number | null
  tokens_per_second: number | null
}

/** Automatická analýza hotové odpovědi, podobnosti jsou v rozsahu 0 až 1. */
export interface AnswerAnalysis {
  sentences: number
  sentence_limit: number
  over_limit: boolean
  foreign_script: boolean
  markdown: boolean
  mentions_sources: boolean
  third_person: boolean
  groundedness: number | null
  persona_match: number | null
}

/** Stavová událost nebo výsledek jedné buňky z backendu. */
export interface ComparisonEvent {
  persona_id: string
  model: Model
  status: ComparisonStatus
  text?: string
  error?: string
  context?: RetrievalContext
  stats?: GenerationStats
  analysis?: AnswerAnalysis | null
}

/** Výsledky indexované podle ID persony a názvu modelu. */
export type ComparisonResults = Record<string, Record<Model, ComparisonEvent>>

/** Data odesílaná při spuštění generování. */
export interface ComparisonRequest {
  question: string
  persona_ids: string[]
  models: Model[]
  run_id: string
}

/** Výběr určující rozměry a popisky matice. */
export interface ComparisonMatrixProps {
  personas: Persona[]
  models: Model[]
  modelDetails: Record<Model, ModelDetails>
  results: ComparisonResults
  onSkip: (personaId: string, model: Model) => void
}

/** Podklady jedné odpovědi. */
export interface SourcesInfoProps {
  context: RetrievalContext
}

/** ID porovnání, jehož výsledky se stahují. */
export interface ResultsDownloadProps {
  runId: string
}

/** Analýza jedné odpovědi. */
export interface AnswerAnalysisInfoProps {
  analysis: AnswerAnalysis
}

/** Měření jedné odpovědi. */
export interface GenerationStatsInfoProps {
  stats: GenerationStats
}

/** Vlastnosti karty s odpovědí. */
export interface AnswerCardProps {
  result?: ComparisonEvent
  onSkip: () => void
}

/** Text odpovědi modelu ve formátu Markdown. */
export interface AnswerTextProps {
  text: string
}
