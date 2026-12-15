import { Link, useParams } from 'react-router'
import { useMeetings } from '../api/useRemote.ts'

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
    <main className="min-h-screen bg-neutral-950 px-6 py-4 text-neutral-100">
      <header className="mb-6">
        <Link
          to={`/replays?year=${yearParam}`}
          className="text-sm text-neutral-400 hover:text-neutral-100"
        >
          ← {yearParam} tracks
        </Link>
      </header>

      {meetings.status === 'loading' && <p className="text-neutral-400">Loading sessions…</p>}
      {meetings.status === 'error' && <p role="alert">Couldn't load sessions: {meetings.error}</p>}
      {meetings.status === 'ready' && !meeting && <p>Track not found.</p>}

      {meeting && (
        <>
          <h1 className="text-2xl font-bold">{meeting.circuit_short_name}</h1>
          <p className="mb-6 text-neutral-400">
            {[meeting.country_name, yearParam].filter(Boolean).join(' · ')}
          </p>
          <ul className="grid max-w-md gap-3">
            {meeting.sessions.map((s) => (
              <li key={s.session_key}>
                <Link
                  to={`/session/${s.session_key}`}
                  className="block rounded-lg border border-neutral-800 bg-neutral-900 px-5 py-4 font-semibold transition hover:border-neutral-600 hover:bg-neutral-800"
                >
                  {s.session_name}
                </Link>
              </li>
            ))}
          </ul>
        </>
      )}
    </main>
  )
}

export default MeetingPage
