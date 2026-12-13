import type { CountryFlagProps } from '../types/ModelTypes'

/** České názvy zemí pro popisek vlajky. */
const countryNames = new Intl.DisplayNames(['cs'], { type: 'region' })

/** Vlajka země výrobce jako SVG z knihovny flag-icons; emoji vlajky Windows nezobrazuje. */
export default function CountryFlag({ country }: CountryFlagProps) {
  if (!country || !/^[A-Z]{2}$/.test(country)) return null
  const name = countryNames.of(country) ?? country
  return <span className={`fi fi-${country.toLowerCase()} model-flag`} title={name} role="img" aria-label={name} />
}
