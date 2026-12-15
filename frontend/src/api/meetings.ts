export interface SessionSummary {
  session_key: number
  session_name: string
  session_type: string
  date_start: string | null
}

export interface Meeting {
  meeting_key: number
  circuit_short_name: string
  country_name: string | null
  date_start: string | null
  sessions: SessionSummary[]
}

/** Dev: '/api' is proxied to FastAPI by Vite. Prod: set VITE_API_URL at build time. */
const API_BASE: string = import.meta.env.VITE_API_URL ?? '/api'

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { signal })
  if (!res.ok) throw new Error(`Request failed (${res.status})`)
  return (await res.json()) as T
}

export const fetchYears = (signal?: AbortSignal) => getJson<number[]>('/meetings/years', signal)

export const fetchMeetings = (year: number, signal?: AbortSignal) =>
  getJson<Meeting[]>(`/meetings?year=${year}`, signal)

/**
 * Replays are race-only: keep sessions of type "Race" (this includes Sprint races; qualifying,
 * practice and sprint qualifying have other types) and drop tracks left with no race.
 */
export function raceMeetings(meetings: Meeting[]): Meeting[] {
  return meetings
    .map((m) => ({ ...m, sessions: m.sessions.filter((s) => s.session_type === 'Race') }))
    .filter((m) => m.sessions.length > 0)
}
