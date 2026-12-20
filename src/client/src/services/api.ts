import type { ModelsResponse } from '../types/ModelTypes'
import type { HealthResponse } from '../types/ApiTypes'
import type { Persona, PersonaCreate } from '../types/PersonaTypes'
import type { AnswerAnalysis, ComparisonEvent, ComparisonRequest, GenerationStats, RetrievalContext } from '../types/ComparisonTypes'
import type { ResultsSummary } from '../types/SummaryTypes'

/** Provede požadavek a převede chyby backendu na srozumitelnou zprávu. */
async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, { ...options, signal: AbortSignal.timeout(15000) })
  } catch {
    throw new Error('Backend neodpovídá. Ověřte, že běží, a zkuste to znovu.')
  }
  await checkResponse(response)
  try {
    return await response.json() as T
  } catch {
    throw new Error('Backend vrátil neplatnou odpověď. Zkuste to znovu.')
  }
}

/** Převede neúspěšnou HTTP odpověď na společnou chybovou zprávu. */
async function checkResponse(response: Response): Promise<void> {
  if (!response.ok) {
    let message = `Požadavek se nezdařil (HTTP ${response.status}).`
    try {
      const data = await response.json()
      if (typeof data.detail === 'string') message = data.detail
      else if (response.status === 422) message = 'Zkontrolujte povinná pole a jejich délku.'
    } catch { /* Proxy nemusí vracet JSON. */ }
    throw new Error(message)
  }
}

/** Ověří tvar údajů o podkladech, které posílá backend. */
function isRetrievalContext(value: unknown): value is RetrievalContext {
  const context = value as RetrievalContext
  return typeof context === 'object' && context !== null
    && (context.mode === 'documents' || context.mode === 'none')
    && Array.isArray(context.sources) && context.sources.every(source => typeof source === 'string')
    && (context.warning === undefined || typeof context.warning === 'string')
}

/** Ověří tvar měření odpovědi, nepovinné hodnoty mohou chybět jako null. */
function isGenerationStats(value: unknown): value is GenerationStats {
  const stats = value as Record<string, unknown>
  const isNumber = (item: unknown) => typeof item === 'number' && Number.isFinite(item)
  return typeof stats === 'object' && stats !== null
    && isNumber(stats.retrieval_ms) && isNumber(stats.generation_ms)
    && ['first_token_ms', 'load_ms', 'prompt_tokens', 'output_tokens', 'tokens_per_second']
      .every(key => stats[key] === null || isNumber(stats[key]))
}

/** Ověří tvar analýzy odpovědi. */
function isAnswerAnalysis(value: unknown): value is AnswerAnalysis {
  const analysis = value as Record<string, unknown>
  const isScore = (item: unknown) => item === null || (typeof item === 'number' && Number.isFinite(item))
  return typeof analysis === 'object' && analysis !== null
    && typeof analysis.sentences === 'number' && typeof analysis.sentence_limit === 'number'
    && ['over_limit', 'foreign_script', 'markdown', 'mentions_sources', 'third_person'].every(key => typeof analysis[key] === 'boolean')
    && isScore(analysis.groundedness) && isScore(analysis.persona_match)
}

/** Ověří jeden řádek stavového proudu před předáním do Reactu. */
function parseComparisonEvent(line: string): ComparisonEvent {
  const event = JSON.parse(line) as ComparisonEvent
  if (!event || typeof event.persona_id !== 'string' || typeof event.model !== 'string'
    || !['waiting', 'generating', 'done', 'error'].includes(event.status)
    || (event.text !== undefined && typeof event.text !== 'string')
    || (event.status === 'done' && typeof event.text !== 'string')
    || (event.status === 'error' && typeof event.error !== 'string')
    || (event.context !== undefined && !isRetrievalContext(event.context))
    || (event.stats !== undefined && !isGenerationStats(event.stats))
    || (event.analysis !== undefined && event.analysis !== null && !isAnswerAnalysis(event.analysis))) {
    throw new Error('Backend vrátil neplatný stav generování.')
  }
  return event
}

/** Průběžně čte odpověď ve formátu NDJSON. */
export async function compare(
  data: ComparisonRequest,
  onEvent: (event: ComparisonEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  let response: Response
  try {
    response = await fetch('/api/compare', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
      signal,
    })
  } catch {
    throw new Error('Backend není dostupný. Zkuste požadavek znovu.')
  }
  await checkResponse(response)
  if (!response.body) throw new Error('Backend nevrátil proud odpovědí.')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  try {
    while (true) {
      const { done, value } = await reader.read()
      buffer += done ? decoder.decode() : decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() ?? ''
      for (const line of lines) {
        if (line.trim()) onEvent(parseComparisonEvent(line))
      }
      if (done) break
    }
    if (buffer.trim()) onEvent(parseComparisonEvent(buffer))
  } catch (error) {
    if (error instanceof TypeError) throw new Error('Spojení s backendem bylo přerušeno. Zkuste požadavek znovu.', { cause: error })
    if (error instanceof SyntaxError) throw new Error('Backend vrátil neplatnou odpověď.', { cause: error })
    throw error
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}

/** Stáhne uložené výsledky jednoho porovnání. */
export async function downloadResults(runId: string): Promise<Blob> {
  let response: Response
  try {
    response = await fetch(`/api/results/${encodeURIComponent(runId)}`, { signal: AbortSignal.timeout(15000) })
  } catch {
    throw new Error('Backend neodpovídá. Ověřte, že běží, a zkuste to znovu.')
  }
  await checkResponse(response)
  return response.blob()
}

/** Načte souhrn analýzy jednoho porovnání, bez ID všech uložených výsledků. */
export function getSummary(runId: string | null) {
  return request<ResultsSummary>(`/results/summary${runId ? `?run_id=${encodeURIComponent(runId)}` : ''}`)
}

/** Ověří dostupnost stávajícího API. */
export function getHealth() {
  return request<HealthResponse>('/health')
}

/** Načte aktuální JSON konfigurace person. */
export function getPersonas() {
  return request<Persona[]>('/personas')
}

/** Načte skutečně nainstalované modely Ollamy. */
export async function getModels(): Promise<ModelsResponse> {
  const data = await request<ModelsResponse>('/models')
  return { models: [...new Set(data.models)], details: data.details ?? {} }
}

/** Uloží novou osobnost. */
export function createPersona(persona: PersonaCreate) {
  return request<Persona>('/personas', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(persona),
  })
}

/** Sjednotí zobrazení neočekávaných chyb v komponentách. */
export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Nastala neočekávaná chyba.'
}
