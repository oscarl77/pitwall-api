import { Link, useSearchParams } from 'react-router'
import { useMeetings, useYears } from '../api/useRemote.ts'
import { CountryFlag } from '../components/CountryFlag.tsx'
import { shortDate } from '../replay/format/shortDate.ts'

/** Route `/replays?year=2025`: year dropdown (top-left) + a grid of race tracks for that year. */
function ReplaysPage() {
  const [params, setParams] = useSearchParams()
  const years = useYears()

  const available = years.status === 'ready' ? years.data : []
  const requested = Number(params.get('year'))
  // Use the URL's year if it has data, otherwise fall back to the newest year.
  const year = available.includes(requested) ? requested : (available[0] ?? null)
  const meetings = useMeetings(year)

  return (
    <main className="min-h-screen bg-neutral-950 px-6 py-4 text-neutral-100">
      <header className="mb-6 flex items-center gap-4">
        <Link to="/" className="text-sm text-neutral-400 hover:text-neutral-100">
          ← Home
        </Link>
        <label className="flex items-center gap-2 text-sm">
          <span className="text-neutral-400">Year</span>
          <select
            value={year ?? ''}
            disabled={year === null}
            onChange={(e) => setParams({ year: e.target.value })}
            className="rounded border border-neutral-700 bg-neutral-900 px-2 py-1"
          >
            {available.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
        </label>
      </header>

      {years.status === 'error' && <p role="alert">Couldn't load years: {years.error}</p>}
      {years.status === 'ready' && available.length === 0 && (
        <p className="text-neutral-400">No race replays available yet.</p>
      )}
      {year !== null && meetings.status === 'loading' && (
        <p className="text-neutral-400">Loading tracks…</p>
      )}
      {meetings.status === 'error' && <p role="alert">Couldn't load tracks: {meetings.error}</p>}

      {meetings.status === 'ready' && (
        <ul className="grid grid-cols-[repeat(auto-fill,minmax(14rem,1fr))] gap-4">
          {meetings.data.map((m) => (
            <li key={m.meeting_key}>
              <Link
                to={`/replays/${year}/${m.meeting_key}`}
                className="relative block h-full rounded-lg border border-neutral-800 bg-neutral-900 p-4 transition hover:border-neutral-600 hover:bg-neutral-800"
              >
                <CountryFlag
                  country={m.country_name}
                  className="absolute top-3 right-3 h-4 w-6 rounded-sm shadow"
                />
                <span className="block pr-8 font-semibold">{m.circuit_short_name}</span>
                <span className="block text-sm text-neutral-400">{m.country_name ?? ''}</span>
                <span className="mt-3 block text-xs text-neutral-500">{shortDate(m.date_start)}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </main>
  )
}

export default ReplaysPage
