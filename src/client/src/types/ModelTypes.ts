/** Název modelu vrácený Ollamou včetně případného tagu. */
export type Model = string

/** Kde model běží: lokálně v Ollamě, nebo vzdáleně v e-INFRA CZ. */
export type ModelProvider = 'ollama' | 'einfra'

/** Doplňující údaje o modelu z data/models.json. */
export interface ModelDetails {
  company: string | null
  country: string | null
  released: string | null
  size: number | null
  provider: ModelProvider
}

/** Kód země výrobce podle ISO 3166-1. */
export interface CountryFlagProps {
  country: string | null
}

/** Odpověď endpointu modelů. */
export interface ModelsResponse {
  models: Model[]
  details: Record<Model, ModelDetails>
}
