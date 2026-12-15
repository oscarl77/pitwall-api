import { Link, useParams } from 'react-router'
import { useMeetings } from '../api/useRemote.ts'
import { CountryFlag } from '../components/CountryFlag.tsx'
import { barLinkClass, PageBar } from '../components/PageBar.tsx'

/** Route `/replays/:year/:meetingKey`: pick which race of a track weekend to replay (Race, or Sprint when there was one). */
function MeetingPage() {
  const { year: yearParam, meetingKey } = useParams()
  const year = Number(yearParam)
  const meetings = useMeetings(Number.isInteger(year) ? year : null)
  const meeting =
    meetings.status === 'ready'
      ? meetings.data.find((m) => m.meeting_key === Number(meetingKey))
      : undefined

  return (
    <div className="min-h-screen">
      <PageBar>
        <Link to={`/replays?year=${yearParam}`} className={barLinkClass}>
          ← {yearParam} races
        </Link>
      </PageBar>

      <main className="mx-auto max-w-2xl px-6 py-10">
        {meetings.status === 'loading' && <p className="text-neutral-400">Loading sessions…</p>}
        {meetings.status === 'error' && <p role="alert">Couldn't load sessions: {meetings.error}</p>}
        {meetings.status === 'ready' && !meeting && <p>Track not found.</p>}

        {meeting && (
          <>
            <div className="mb-8 flex items-center gap-4">
              <CountryFlag
                country={meeting.country_name}
                className="h-6 w-9 rounded shadow ring-1 ring-white/10"
              />
              <div>
                <h1 className="text-3xl font-bold tracking-tight">{meeting.circuit_short_name}</h1>
                <p className="text-neutral-400">
                  {[meeting.country_name, yearParam].filter(Boolean).join(' · ')}
                </p>
              </div>
            </div>
            <ul className="grid gap-3">
              {meeting.sessions.map((s) => (
                <li key={s.session_key}>
                  <Link
                    to={`/session/${s.session_key}`}
                    className="group flex items-center justify-between rounded-xl border border-neutral-800 bg-neutral-900/60 px-5 py-4 font-semibold transition hover:border-accent/60 hover:bg-neutral-900"
                  >
                    {s.session_name}
                    <span
                      aria-hidden="true"
                      className="text-neutral-500 transition group-hover:translate-x-1 group-hover:text-accent"
                    >
                      ▶
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </>
        )}
      </main>
    </div>
  )
}

export default MeetingPage
