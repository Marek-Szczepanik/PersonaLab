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

/** Podklady předané modelu podle backendového vyhledávání; nepochází z textu modelu. */
export interface RetrievalContext {
  mode: 'documents' | 'none'
  sources: string[]
  warning?: string
}

/** Stavová událost nebo výsledek jedné buňky z backendu. */
export interface ComparisonEvent {
  persona_id: string
  model: Model
  status: ComparisonStatus
  text?: string
  error?: string
  context?: RetrievalContext
}

/** Výsledky indexované podle ID persony a názvu modelu. */
export type ComparisonResults = Record<string, Record<Model, ComparisonEvent>>

/** Data odesílaná při spuštění generování. */
export interface ComparisonRequest {
  question: string
  persona_ids: string[]
  models: Model[]
}

/** Výběr určující rozměry a popisky matice. */
export interface ComparisonMatrixProps {
  personas: Persona[]
  models: Model[]
  modelDetails: Record<Model, ModelDetails>
  anonymous: boolean
  results: ComparisonResults
  onSkip: (personaId: string, model: Model) => void
}

/** Podklady jedné odpovědi a režim jejich zobrazení. */
export interface SourcesInfoProps {
  context: RetrievalContext
  anonymous: boolean
}

/** Stav jediné karty; před odesláním otázky není výsledek přítomen. */
export interface AnswerCardProps {
  result?: ComparisonEvent
  anonymous: boolean
  onSkip: () => void
}

/** Text odpovědi modelu ve formátu Markdown. */
export interface AnswerTextProps {
  text: string
}
