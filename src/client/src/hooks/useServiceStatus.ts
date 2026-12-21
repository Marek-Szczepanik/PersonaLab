import { useEffect, useState } from 'react'
import { getHealth } from '../services/api'
import type { HealthResponse, ServiceHealth } from '../types/ApiTypes'

/** Interval obnovení stavu služeb v milisekundách. */
const REFRESH_INTERVAL = 60000

/** Průběžně zjišťuje stav backendu, Ollamy a e-INFRA, aby se projevilo i pozdější spuštění služby. */
export function useServiceStatus(): ServiceHealth {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [backendError, setBackendError] = useState(false)

  useEffect(() => {
    let active = true
    const check = () => getHealth()
      .then(data => { if (active) { setHealth(data); setBackendError(false) } })
      .catch(() => { if (active) setBackendError(true) })
    void check()
    const timer = setInterval(() => void check(), REFRESH_INTERVAL)
    return () => {
      active = false
      clearInterval(timer)
    }
  }, [])

  return { health, backendError }
}
