/** Stav lokální Ollamy. */
export type OllamaState = 'ok' | 'unavailable'

/** Stav připojení k e-INFRA CZ. */
export type EinfraState = 'ok' | 'unconfigured' | 'unauthorized' | 'unavailable'

/** Stav backendu a služeb, na kterých závisí generování a podklady. */
export interface HealthResponse {
  status: string
  ollama: OllamaState
  einfra: EinfraState
}

/** Stav kontrolky: v pořádku, chyba, nenastaveno, nebo se teprve zjišťuje. */
export type IndicatorState = 'ok' | 'error' | 'off' | 'pending'

/** Jedna kontrolka služby s podrobností pro popisek. */
export interface ServiceIndicatorProps {
  label: string
  state: IndicatorState
  detail: string
}

/** Poslední zjištěný stav služeb a informace, jestli backend přestal odpovídat. */
export interface ServiceHealth {
  health: HealthResponse | null
  backendError: boolean
}

/** Kontrolky zobrazují stav z hooku useServiceStatus. */
export type ServiceStatusProps = ServiceHealth
