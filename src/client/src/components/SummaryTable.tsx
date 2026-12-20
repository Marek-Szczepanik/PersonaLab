import type { SummaryTableProps } from '../types/SummaryTypes'
import { formatNumber, formatShare } from '../utils/formatNumber'
import { displayModelName } from '../utils/modelName'

/** Tabulka průměrů a podílů za modely nebo persony. */
export default function SummaryTable({ title, rows }: SummaryTableProps) {
  return (
    <div className="summary-table-wrap" tabIndex={0} role="region" aria-label={title}>
      <table className="summary-table">
        <caption>{title}</caption>
        <thead>
          <tr>
            <th scope="col">Název</th>
            <th scope="col">Odpovědi</th>
            <th scope="col" title="Průměrný počet vět">Věty</th>
            <th scope="col" title="Podíl odpovědí nad limitem vět">Nad limit</th>
            <th scope="col">Markdown</th>
            <th scope="col">Cizí písmo</th>
            <th scope="col" title="Podíl odpovědí, které zmiňují podklady">Zmínky podkladů</th>
            <th scope="col" title="Podíl odpovědí, kde persona mluví o sobě jménem">3. osoba</th>
            <th scope="col" title="Průměrná podobnost odpovědi s předanými úryvky (0 až 1)">Podklady</th>
            <th scope="col" title="Průměrný podíl nejbližších úryvků patřících personě">Persona</th>
            <th scope="col">tok/s</th>
            <th scope="col" title="Průměrná doba do prvního tokenu">1. token</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={row.name}>
              <th scope="row" title={row.name}>{displayModelName(row.label)}</th>
              <td>{row.answers}</td>
              <td>{formatNumber(row.sentences)}</td>
              <td>{formatShare(row.over_limit)}</td>
              <td>{formatShare(row.markdown)}</td>
              <td>{formatShare(row.foreign_script)}</td>
              <td>{formatShare(row.mentions_sources)}</td>
              <td>{formatShare(row.third_person)}</td>
              <td>{formatNumber(row.groundedness, 2)}</td>
              <td>{formatShare(row.persona_match)}</td>
              <td>{formatNumber(row.tokens_per_second)}</td>
              <td>{row.first_token_ms === null ? '–' : `${formatNumber(row.first_token_ms / 1000)} s`}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
