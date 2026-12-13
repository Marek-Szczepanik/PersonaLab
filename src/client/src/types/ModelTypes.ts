/** Název modelu vrácený Ollamou včetně případného tagu. */
export type Model = string

/** Doplňující údaje o modelu; výrobce, země a datum vydání pochází z data/models.json. */
export interface ModelDetails {
  company: string | null
  country: string | null
  released: string | null
  size: number | null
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
