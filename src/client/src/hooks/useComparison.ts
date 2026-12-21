import { useEffect, useRef, useState } from 'react'
import { compare, errorMessage } from '../services/api'
import type { ComparisonController, ComparisonEvent, ComparisonResults, ComparisonRun } from '../types/ComparisonTypes'
import type { Model } from '../types/ModelTypes'
import type { Persona } from '../types/PersonaTypes'
import { createRunId } from '../utils/runId'

/** Řídí porovnání: postupné volání buněk, přeskočení, zastavení a průběžné výsledky. */
export function useComparison(): ComparisonController {
  const [results, setResults] = useState<ComparisonResults>({})
  const [runId, setRunId] = useState<string | null>(null)
  const [comparing, setComparing] = useState(false)
  const comparisonRun = useRef<ComparisonRun | null>(null)

  // Při zavření stránky se rozpracované volání zruší.
  useEffect(() => () => {
    const run = comparisonRun.current
    comparisonRun.current = null
    if (run) { run.stopped = true; run.controller?.abort() }
  }, [])

  /** Aktualizuje pouze existující buňku aktuálního porovnání. */
  function updateCell(event: ComparisonEvent) {
    setResults(current => {
      if (!current[event.persona_id]?.[event.model]) return current
      return {
        ...current,
        [event.persona_id]: {
          ...current[event.persona_id],
          [event.model]: { ...current[event.persona_id][event.model], ...event },
        },
      }
    })
  }

  /** Přeruší aktuální volání a zabrání spuštění dalších kombinací. */
  function stop() {
    const run = comparisonRun.current
    if (!run) return
    run.stopped = true
    run.controller?.abort()
  }

  /** Přeruší jen aktivní buňku, ostatní kombinace pokračují. */
  function skip(personaId: string, model: Model) {
    const run = comparisonRun.current
    if (run?.personaId === personaId && run.model === model && !run.stopped) run.controller?.abort()
  }

  /** Volá kombinace postupně, aby šlo každé volání samostatně přerušit. */
  async function start(question: string, chosenPersonas: Persona[], selectedModels: Model[]) {
    if (comparisonRun.current) return
    const run: ComparisonRun = { controller: null, personaId: null, model: null, stopped: false }
    comparisonRun.current = run
    const id = createRunId()
    setRunId(id)
    setComparing(true)
    setResults(Object.fromEntries(chosenPersonas.map(persona => [persona.id,
      Object.fromEntries(selectedModels.map(model => [model, {
        persona_id: persona.id, model, status: 'waiting',
      }])),
    ])))
    try {
      for (const model of selectedModels) {
        for (const persona of chosenPersonas) {
          if (run.stopped || comparisonRun.current !== run) return
          const controller = new AbortController()
          run.controller = controller
          run.personaId = persona.id
          run.model = model
          let finished = false
          let failure = 'Generování bylo přerušeno před dokončením odpovědi.'
          try {
            await compare({ question: question.trim(), persona_ids: [persona.id], models: [model], run_id: id }, event => {
              if (comparisonRun.current !== run || controller.signal.aborted || run.stopped) return
              if (event.persona_id !== persona.id || event.model !== model) return
              finished = event.status === 'done' || event.status === 'error'
              updateCell(event)
            }, controller.signal)
          } catch (error) {
            failure = errorMessage(error)
          } finally {
            run.controller = null
          }
          if (comparisonRun.current !== run) return
          if (!finished) {
            updateCell({
              persona_id: persona.id,
              model,
              status: controller.signal.aborted ? (run.stopped ? 'cancelled' : 'skipped') : 'error',
              ...(controller.signal.aborted ? {} : { error: failure }),
            })
          }
        }
      }
    } finally {
      if (comparisonRun.current === run) {
        setResults(current => Object.fromEntries(Object.entries(current).map(([personaId, cells]) => [personaId,
          Object.fromEntries(Object.entries(cells).map(([model, cell]) => [model,
            cell.status === 'waiting' || cell.status === 'generating'
              ? run.stopped
                ? { ...cell, status: 'cancelled' }
                : { ...cell, status: 'error', error: 'Generování bylo přerušeno před dokončením odpovědi.' }
              : cell,
          ])),
        ])))
        comparisonRun.current = null
        setComparing(false)
      }
    }
  }

  /** Smaže výsledky, například po změně otázky nebo výběru. */
  function clear() {
    setResults({})
  }

  return { results, runId, comparing, start, stop, skip, clear }
}
