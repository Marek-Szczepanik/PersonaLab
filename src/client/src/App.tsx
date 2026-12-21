import { useCallback, useEffect, useState } from 'react'
import ComparisonMatrix from './components/ComparisonMatrix'
import CreatePersonaDialog from './components/CreatePersonaDialog'
import ModelSelector from './components/ModelSelector'
import PersonaSelector from './components/PersonaSelector'
import QuestionForm from './components/QuestionForm'
import ResultsDownload from './components/ResultsDownload'
import SelectorsToggle from './components/SelectorsToggle'
import ServiceStatus from './components/ServiceStatus'
import SummaryDialog from './components/SummaryDialog'
import { useComparison } from './hooks/useComparison'
import { useServiceStatus } from './hooks/useServiceStatus'
import { errorMessage, getModels, getPersonas } from './services/api'
import type { Persona } from './types/PersonaTypes'
import type { Model, ModelDetails } from './types/ModelTypes'
import './App.css'

/** Skládá rozhraní a udržuje výběry i průběžné výsledky porovnání. */
export default function App() {
  const [personas, setPersonas] = useState<Persona[]>([])
  const [models, setModels] = useState<Model[]>([])
  const [modelDetails, setModelDetails] = useState<Record<Model, ModelDetails>>({})
  const [selectedPersonas, setSelectedPersonas] = useState<string[]>([])
  const [selectedModels, setSelectedModels] = useState<Model[]>([])
  const [personasLoading, setPersonasLoading] = useState(true)
  const [modelsLoading, setModelsLoading] = useState(true)
  const [personasError, setPersonasError] = useState('')
  const [modelsError, setModelsError] = useState('')
  const [selectorsOpen, setSelectorsOpen] = useState(true)
  const [question, setQuestion] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [summaryOpen, setSummaryOpen] = useState(false)
  const { health, backendError } = useServiceStatus()
  const { results, runId, comparing, start, stop, skip, clear } = useComparison()

  /** Obnoví konfigurace person a zachová pouze platný výběr. */
  const loadPersonas = useCallback(async () => {
    setPersonasLoading(true)
    setPersonasError('')
    try {
      const data = await getPersonas()
      setPersonas(data)
      setSelectedPersonas(current => current.filter(id => data.some(persona => persona.id === id)))
    } catch (error) { setPersonasError(errorMessage(error)) }
    finally { setPersonasLoading(false) }
  }, [])

  /** Obnoví seznam Ollamy a vyřadí již nedostupné modely z výběru. */
  const loadModels = useCallback(async () => {
    setModelsLoading(true)
    setModelsError('')
    try {
      const data = await getModels()
      setModels(data.models)
      setModelDetails(data.details)
      setSelectedModels(current => data.models.filter(model => current.includes(model)))
    } catch (error) { setModelsError(errorMessage(error)) }
    finally { setModelsLoading(false) }
  }, [])

  useEffect(() => {
    let active = true
    void getPersonas().then(data => {
      if (!active) return
      setPersonas(data)
      setSelectedPersonas(data.slice(0, 2).map(persona => persona.id))
    }).catch(error => { if (active) setPersonasError(errorMessage(error)) })
      .finally(() => { if (active) setPersonasLoading(false) })
    void getModels().then(data => {
      if (!active) return
      setModels(data.models)
      setModelDetails(data.details)
      // Vzdálené modely se předvybírají jen tehdy, když žádný lokální model není.
      const local = data.models.filter(model => data.details[model]?.provider !== 'einfra')
      setSelectedModels(local.length > 0 ? local : data.models)
    }).catch(error => { if (active) setModelsError(errorMessage(error)) })
      .finally(() => { if (active) setModelsLoading(false) })
    return () => { active = false }
  }, [])

  /** Zařadí uloženou konfiguraci do nabídky i aktuálního porovnání. */
  function handleCreated(persona: Persona) {
    setPersonas(current => [...current.filter(item => item.id !== persona.id), persona])
    setSelectedPersonas(current => [...new Set([...current, persona.id])])
    setPersonasError('')
    setCreateOpen(false)
    clear()
  }

  const chosenPersonas = selectedPersonas.flatMap(id => personas.filter(persona => persona.id === id))
  const canSubmit = Boolean(question.trim() && chosenPersonas.length && selectedModels.length
    && !personasLoading && !modelsLoading && !comparing)

  return (
    <div className="app-shell">
      <header className="site-header">
        <h1 className="brand">PersonaLab</h1>
        <ServiceStatus health={health} backendError={backendError} />
      </header>
      <main className="workspace">
        <section className="comparison-panel" aria-label="Porovnání person a modelů">
          {selectorsOpen && <fieldset id="selectors" className="selectors" disabled={comparing}>
            <PersonaSelector
              personas={personas}
              selected={selectedPersonas}
              loading={personasLoading}
              error={personasError}
              onChange={selected => { setSelectedPersonas(selected); clear() }}
              onCreate={() => setCreateOpen(true)}
              onRetry={() => void loadPersonas()}
            />
            <ModelSelector
              models={models}
              selected={selectedModels}
              loading={modelsLoading}
              error={modelsError}
              onChange={selected => { setSelectedModels(models.filter(model => selected.includes(model))); clear() }}
              onRetry={() => void loadModels()}
            />
          </fieldset>}
          <div className="matrix-toolbar">
            <SelectorsToggle
              open={selectorsOpen}
              personaCount={chosenPersonas.length}
              modelCount={selectedModels.length}
              onToggle={() => setSelectorsOpen(open => !open)}
            />
            <div className="toolbar-actions">
              {runId && Object.keys(results).length > 0 && <ResultsDownload runId={runId} />}
              <button type="button" className="toolbar-button" onClick={() => setSummaryOpen(true)}>Souhrn</button>
            </div>
          </div>
          <ComparisonMatrix personas={chosenPersonas} models={selectedModels} modelDetails={modelDetails} results={results} onSkip={skip} />
          <QuestionForm
            question={question}
            onChange={value => { setQuestion(value); clear() }}
            onSubmit={() => { if (canSubmit) void start(question, chosenPersonas, selectedModels) }}
            onStop={stop}
            busy={comparing}
            canSubmit={canSubmit}
          />
        </section>
      </main>
      {createOpen && <CreatePersonaDialog onClose={() => setCreateOpen(false)} onCreated={handleCreated} />}
      {summaryOpen && <SummaryDialog runId={runId} onClose={() => setSummaryOpen(false)} />}
    </div>
  )
}
