import { useEffect, useState } from 'react'
import type { ReplayClockState } from './reducer.ts'

const TICK_MS = 100

/**
 * Session time (epoch ms) extrapolated between snapshots. The server only sends a clock
 * when something changes, so while playing we advance it locally: last clock + elapsed
 * wall time x speed. Clamped to [startMs, endMs] when those are known.
 */
export function useInterpolatedTime(
  clock: ReplayClockState | null,
  startMs: number | null,
  endMs: number | null,
): number | null {
  const [now, setNow] = useState(() => Date.now())
  const playing = clock !== null && !clock.isPaused

  useEffect(() => {
    if (!playing) return
    const id = setInterval(() => setNow(Date.now()), TICK_MS)
    return () => clearInterval(id)
  }, [playing])

  if (!clock) return null
  const elapsed = playing ? Math.max(0, now - clock.receivedAtMs) * clock.speed : 0
  let t = clock.sessionTimeMs + elapsed
  if (endMs !== null) t = Math.min(t, endMs)
  if (startMs !== null) t = Math.max(t, startMs)
  return t
}
