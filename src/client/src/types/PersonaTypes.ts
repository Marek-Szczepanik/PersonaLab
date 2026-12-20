/** Konfigurace osobnosti uložená na backendu. */
export interface Persona {
  id: string
  name: string
  description: string
  system_prompt: string
}

/** Údaje formuláře pro novou osobnost. */
export type PersonaCreate = Omit<Persona, 'id'>
