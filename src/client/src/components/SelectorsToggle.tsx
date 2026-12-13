import type { SelectorsToggleProps } from '../types/FormTypes'

/** Skryje nebo zobrazí výběr person a modelů; ve skrytém stavu ukáže počet vybraných. */
export default function SelectorsToggle({ open, personaCount, modelCount, onToggle }: SelectorsToggleProps) {
  return (
    <button type="button" className="selectors-toggle" aria-expanded={open} aria-controls="selectors" onClick={onToggle}>
      <span aria-hidden="true">{open ? '▴' : '▾'}</span>
      {open ? 'Skrýt výběr' : `Zobrazit výběr · persony ${personaCount} · modely ${modelCount}`}
    </button>
  )
}
