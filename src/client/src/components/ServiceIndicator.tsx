import type { ServiceIndicatorProps } from '../types/ApiTypes'

/** Barevná tečka s názvem služby, podrobnost je v popisku i pro čtečky obrazovky. */
export default function ServiceIndicator({ label, state, detail }: ServiceIndicatorProps) {
  return (
    <span className={`service-indicator ${state}`} title={detail}>
      <span className="service-dot" aria-hidden="true" />
      {label}
      <span className="sr-only">: {detail}</span>
    </span>
  )
}
