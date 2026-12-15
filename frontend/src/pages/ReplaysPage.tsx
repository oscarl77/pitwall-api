import { Link, useSearchParams } from 'react-router'
import { useMeetings, useYears } from '../api/useRemote.ts'
import { CountryFlag } from '../components/CountryFlag.tsx'
import { barLinkClass, PageBar } from '../components/PageBar.tsx'
import { shortDate } from '../replay/format/shortDate.ts'

function TrackSkeletons() {
  return (
    <>
      <p role="status" className="sr-only">
        Loading tracks…
      </p>
      <ul aria-hidden="true" className="grid grid-cols-[repeat(auto-fill,minmax(15rem,1fr))] gap-4">
        {Array.from({ length: 8 }, (_, i) => (
          <li key={i} className="h-28 animate-pulse rounded-xl border border-neutral-800 bg-neutral-900/60" />
        ))}
      </ul>
    </>
  )
}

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
    <div className="min-h-screen">
      <PageBar>
        <label className="flex items-center gap-3 text-sm">
          <span className="text-neutral-400">Year</span>
          <select
            value={year ?? ''}
            disabled={year === null}
            onChange={(e) => setParams({ year: e.target.value })}
            className="cursor-pointer rounded-lg border border-neutral-700 bg-neutral-900 px-3 py-1.5 font-semibold transition hover:border-neutral-500 disabled:opacity-40"
          >
            {available.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
        </label>
        <Link to="/" className={barLinkClass}>
          Home
        </Link>
      </PageBar>

      <main className="mx-auto max-w-6xl px-6 py-8">
        <h1 className="mb-6 text-2xl font-bold tracking-tight">
          Race replays
          {year !== null && <span className="ml-3 font-normal text-neutral-500">{year}</span>}
        </h1>

        {years.status === 'error' && <p role="alert">Couldn't load years: {years.error}</p>}
        {years.status === 'ready' && available.length === 0 && (
          <p className="text-neutral-400">No race replays available yet.</p>
        )}
        {(years.status === 'loading' || (year !== null && meetings.status === 'loading')) && (
          <TrackSkeletons />
        )}
        {meetings.status === 'error' && <p role="alert">Couldn't load tracks: {meetings.error}</p>}

        {meetings.status === 'ready' && (
          <ul className="grid grid-cols-[repeat(auto-fill,minmax(15rem,1fr))] gap-4">
            {meetings.data.map((m) => (
              <li key={m.meeting_key}>
                <Link
                  to={`/replays/${year}/${m.meeting_key}`}
                  className="group relative flex h-28 flex-col justify-between overflow-hidden rounded-xl border border-neutral-800 bg-neutral-900/60 p-4 transition duration-150 hover:-translate-y-0.5 hover:border-neutral-600 hover:bg-neutral-900"
                >
                  <span
                    aria-hidden="true"
                    className="absolute inset-y-0 left-0 w-0.5 bg-accent opacity-0 transition group-hover:opacity-100"
                  />
                  <CountryFlag
                    country={m.country_name}
                    className="absolute top-4 right-4 h-4 w-6 rounded-sm shadow ring-1 ring-white/10"
                  />
                  <span>
                    <span className="block pr-10 font-semibold leading-tight">
                      {m.circuit_short_name}
                    </span>
                    <span className="mt-0.5 block text-sm text-neutral-400">
                      {m.country_name ?? ''}
                    </span>
                  </span>
                  <span className="text-xs tracking-wide text-neutral-500 uppercase">
                    {shortDate(m.date_start)}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  )
}

export default ReplaysPage
