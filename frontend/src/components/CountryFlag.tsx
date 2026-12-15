import AE from 'country-flag-icons/react/3x2/AE'
import AT from 'country-flag-icons/react/3x2/AT'
import AU from 'country-flag-icons/react/3x2/AU'
import AZ from 'country-flag-icons/react/3x2/AZ'
import BE from 'country-flag-icons/react/3x2/BE'
import BH from 'country-flag-icons/react/3x2/BH'
import BR from 'country-flag-icons/react/3x2/BR'
import CA from 'country-flag-icons/react/3x2/CA'
import CN from 'country-flag-icons/react/3x2/CN'
import ES from 'country-flag-icons/react/3x2/ES'
import GB from 'country-flag-icons/react/3x2/GB'
import HU from 'country-flag-icons/react/3x2/HU'
import IT from 'country-flag-icons/react/3x2/IT'
import JP from 'country-flag-icons/react/3x2/JP'
import MC from 'country-flag-icons/react/3x2/MC'
import MX from 'country-flag-icons/react/3x2/MX'
import NL from 'country-flag-icons/react/3x2/NL'
import QA from 'country-flag-icons/react/3x2/QA'
import SA from 'country-flag-icons/react/3x2/SA'
import SG from 'country-flag-icons/react/3x2/SG'
import US from 'country-flag-icons/react/3x2/US'

type Flag = typeof AE

// OpenF1 `country_name` -> flag. Only the countries F1 visits are imported, to keep the bundle small.
// Add a line here (and its import above) when a new country joins the calendar.
const FLAGS: Record<string, Flag> = {
  Australia: AU,
  Austria: AT,
  Azerbaijan: AZ,
  Bahrain: BH,
  Belgium: BE,
  Brazil: BR,
  Canada: CA,
  China: CN,
  Hungary: HU,
  Italy: IT,
  Japan: JP,
  Mexico: MX,
  Monaco: MC,
  Netherlands: NL,
  Qatar: QA,
  'Saudi Arabia': SA,
  Singapore: SG,
  Spain: ES,
  'United Arab Emirates': AE,
  'United Kingdom': GB,
  'United States': US,
}

/** Decorative flag for a country name; renders nothing for unknown/missing countries. */
export function CountryFlag({ country, className }: { country: string | null; className?: string }) {
  const Flag = country ? FLAGS[country] : undefined
  if (!Flag) return null
  return <Flag aria-hidden="true" className={className} />
}
