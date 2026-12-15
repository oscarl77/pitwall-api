import { useEffect, useState } from 'react'
import { fetchMeetings, fetchYears, raceMeetings } from './meetings.ts'
import type { Meeting } from './meetings.ts'
import { fetchTrackOutline } from './track.ts'
import type { TrackOutline } from './track.ts'

export type Remote<T> =
  | { status: 'loading' }
  | { status: 'error'; error: string }
  | { status: 'ready'; data: T }

/** Runs `load` whenever `key` changes; aborts the in-flight request on change/unmount. */
function useRemote<T>(key: unknown, load: (signal: AbortSignal) => Promise<T>): Remote<T> {
  const [result, setResult] = useState<{ key: unknown; value: Remote<T> } | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    load(controller.signal)
      .then((data) => setResult({ key, value: { status: 'ready', data } }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return
        const error = err instanceof Error ? err.message : 'Something went wrong'
        setResult({ key, value: { status: 'error', error } })
      })
    return () => controller.abort()
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `load` is recreated each render; `key` identifies the request
  }, [key])

  // A result for a previous key counts as loading, so a year switch never flashes stale tracks.
  return result && result.key === key ? result.value : { status: 'loading' }
}

export const useYears = () => useRemote('years', fetchYears)

export const useMeetings = (year: number | null): Remote<Meeting[]> =>
  useRemote(year, (signal) =>
    year === null ? Promise.resolve([]) : fetchMeetings(year, signal).then(raceMeetings),
  )

export const useTrackOutline = (sessionKey: number): Remote<TrackOutline | null> =>
  useRemote(`track-${sessionKey}`, (signal) => fetchTrackOutline(sessionKey, signal))
