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
