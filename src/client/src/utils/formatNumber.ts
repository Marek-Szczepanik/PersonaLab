/** Formátuje číslo s českou desetinnou čárkou, chybějící hodnotu jako pomlčku. */
export function formatNumber(value: number | null, digits = 1): string {
  return value === null ? '–' : value.toLocaleString('cs-CZ', { maximumFractionDigits: digits })
}

/** Formátuje podíl 0 až 1 jako procenta. */
export function formatShare(value: number | null): string {
  return value === null ? '–' : `${Math.round(value * 100)} %`
}
