/** Vytvoří ID porovnání z místního času a náhodné přípony, backend ho použije jako název souboru s výsledky. */
export function createRunId(date = new Date()): string {
  const pad = (value: number) => String(value).padStart(2, '0')
  const day = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
  const time = `${pad(date.getHours())}-${pad(date.getMinutes())}-${pad(date.getSeconds())}`
  const suffix = Math.random().toString(36).slice(2, 8).padEnd(6, '0')
  return `${day}_${time}_${suffix}`
}
