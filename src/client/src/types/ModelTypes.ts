/** Název modelu vrácený Ollamou včetně případného tagu. */
export type Model = string

/** Doplňující údaje o modelu; výrobce, země a datum vydání pochází z data/models.json. */
export interface ModelDetails {
  company: string | null
  country: string | null
  released: string | null
  size: number | null
}

/** Odpověď endpointu modelů. */
export interface ModelsResponse {
  models: Model[]
  details: Record<Model, ModelDetails>
}
