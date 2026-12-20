import type { CSSProperties } from 'react'
import type { SummaryChartProps } from '../types/SummaryTypes'
import { displayModelName } from '../utils/modelName'

/** Vodorovný sloupcový graf jedné metriky, řádky jsou seřazené od nejvyšší hodnoty. */
export default function SummaryChart({ title, hint, rows, value, format, max }: SummaryChartProps) {
  const items = rows
    .map(row => ({ row, amount: value(row) }))
    .sort((first, second) => (second.amount ?? -1) - (first.amount ?? -1))
  const top = max ?? Math.max(0, ...items.map(item => item.amount ?? 0))
  return (
    <figure className="summary-chart">
      <figcaption><strong>{title}</strong><span>{hint}</span></figcaption>
      <ul>
        {items.map(({ row, amount }) => {
          const label = displayModelName(row.label)
          const text = amount === null ? '–' : format(amount)
          return (
            <li key={row.name} title={`${label}: ${text}, odpovědí ${row.answers}`}>
              <span className="chart-label">{label}<small>{row.answers}×</small></span>
              <span className="chart-track">
                {amount !== null && top > 0 && <span className="chart-bar" style={{ '--share': Math.min(amount / top, 1) } as CSSProperties} />}
                <span className="chart-value">{text}</span>
              </span>
            </li>
          )
        })}
      </ul>
    </figure>
  )
}
