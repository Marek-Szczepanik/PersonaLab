import ServiceIndicator from './ServiceIndicator'
import type { EinfraState, IndicatorState, ServiceStatusProps } from '../types/ApiTypes'

/** Kontrolka a popisek pro každý stav e-INFRA. */
const einfraStates: Record<EinfraState, [IndicatorState, string]> = {
  ok: ['ok', 'Připojeno k e-INFRA CZ.'],
  unconfigured: ['off', 'Není nastavený API klíč, doplňte PERSONALAB_EINFRA_API_KEY do .env.'],
  unauthorized: ['error', 'e-INFRA odmítla API klíč, zkontrolujte ho v .env.'],
  unavailable: ['error', 'e-INFRA není dostupná.'],
}

/** Stav backendu, lokální Ollamy a e-INFRA CZ. */
export default function ServiceStatus({ health, backendError }: ServiceStatusProps) {
  const known = backendError ? null : health
  const unknown: [IndicatorState, string] = backendError ? ['pending', 'Stav nelze zjistit, backend neodpovídá.'] : ['pending', 'Zjišťování stavu…']
  const backend: [IndicatorState, string] = backendError
    ? ['error', 'Backend neodpovídá, ověřte, že běží.']
    : health ? ['ok', 'Backend běží.'] : ['pending', 'Připojování k backendu…']
  const ollama: [IndicatorState, string] = !known ? unknown
    : known.ollama === 'ok' ? ['ok', 'Ollama běží.']
      : ['error', 'Ollama není dostupná, lokální modely ani vyhledávání podkladů nefungují.']
  const einfra = known ? einfraStates[known.einfra] : unknown
  return (
    <div className="service-status" role="status" aria-label="Stav služeb">
      <ServiceIndicator label="Backend" state={backend[0]} detail={backend[1]} />
      <ServiceIndicator label="Ollama" state={ollama[0]} detail={ollama[1]} />
      <ServiceIndicator label="e-INFRA" state={einfra[0]} detail={einfra[1]} />
    </div>
  )
}
