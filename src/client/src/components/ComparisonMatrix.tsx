import type { CSSProperties } from 'react'
import AnswerCard from './AnswerCard'
import type { ComparisonMatrixProps } from '../types/ComparisonTypes'
import type { ModelDetails } from '../types/ModelTypes'

/** Shrne výrobce, datum vydání a velikost modelu do jednoho řádku; neznámé údaje vynechá. */
function modelSummary(details?: ModelDetails): string {
  if (!details) return ''
  const parts = []
  if (details.company) parts.push(details.company)
  if (details.released) {
    const [year, month] = details.released.split('-')
    parts.push(`${Number(month)}/${year}`)
  }
  if (details.size) parts.push(`${(details.size / 1e9).toLocaleString('cs-CZ', { maximumFractionDigits: 1 })} GB`)
  return parts.join(' · ')
}

/** České názvy zemí pro popisek vlajky. */
const countryNames = new Intl.DisplayNames(['cs'], { type: 'region' })

/** Vlajka země výrobce jako SVG z knihovny flag-icons; emoji vlajky Windows nezobrazuje. */
function CountryFlag({ country }: { country: string | null }) {
  if (!country || !/^[A-Z]{2}$/.test(country)) return null
  const name = countryNames.of(country) ?? country
  return <span className={`fi fi-${country.toLowerCase()} model-flag`} title={name} role="img" aria-label={name} />
}

/** Vykreslí libovolný počet řádků person a sloupců modelů. */
export default function ComparisonMatrix({ personas, models, modelDetails, anonymous, results, onSkip }: ComparisonMatrixProps) {
  if (personas.length === 0 || models.length === 0) {
    return (
      <div className="matrix-empty">
        <p>Vyberte alespoň jednu personu a jeden model.</p>
      </div>
    )
  }

  return (
    <div className="matrix-scroll" style={{ '--rows': personas.length, '--cols': models.length } as CSSProperties} tabIndex={0} role="region" aria-label="Matice porovnání, lze posouvat">
      <table className="comparison-table">
        <caption className="sr-only">Řádky představují persony, sloupce modely. Každá buňka zobrazuje vlastní stav a odpověď.</caption>
        <thead>
          <tr>
            <th scope="col" className="matrix-corner">PERSONA / MODEL</th>
            {models.map(model => (
              <th scope="col" key={model}>
                <span>{model}</span>
                {modelSummary(modelDetails[model]) && (
                  <small><CountryFlag country={modelDetails[model]?.country ?? null} />{modelSummary(modelDetails[model])}</small>
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {personas.map((persona, index) => (
            <tr key={persona.id}>
              <th scope="row">
                <strong>{anonymous ? `Persona ${index + 1}` : persona.name}</strong>
                <small>{anonymous ? 'Identita je skrytá' : persona.description}</small>
              </th>
              {models.map(model => (
                <td key={model}>
                  <AnswerCard result={results[persona.id]?.[model]} anonymous={anonymous} onSkip={() => onSkip(persona.id, model)} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
