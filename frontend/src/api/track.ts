import { getJson, HttpError } from './http.ts'

export type Point = [number, number]

export interface TrackOutline {
  circuit_key: number
  year: number
  session_key: number
  /** Closed loop in OpenF1 track units; the first point is the start/finish line. */
  points: Point[]
}

interface RawTrackOutline {
  circuit_key: number
  year: number
  session_key: number
  points: unknown
}

function parsePoints(raw: unknown): Point[] | null {
  if (!Array.isArray(raw) || raw.length < 3) return null
  const points: Point[] = []
  for (const p of raw) {
    if (!Array.isArray(p) || typeof p[0] !== 'number' || typeof p[1] !== 'number') return null
    points.push([p[0], p[1]])
  }
  return points
}

/** The outline for a session's circuit, or null when none exists (404) or it is unusable. */
export async function fetchTrackOutline(
  sessionKey: number,
  signal?: AbortSignal,
): Promise<TrackOutline | null> {
  try {
    const raw = await getJson<RawTrackOutline>(`/tracks/${sessionKey}`, signal)
    const points = parsePoints(raw.points)
    return points ? { ...raw, points } : null
  } catch (err) {
    if (err instanceof HttpError && err.status === 404) return null
    throw err
  }
}
