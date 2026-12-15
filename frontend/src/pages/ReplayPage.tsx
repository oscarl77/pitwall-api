import { useEffect, useRef } from 'react'
import { Link, useParams } from 'react-router'
import { LapCounter } from '../components/LapCounter.tsx'
import { ReplayControls } from '../components/ReplayControls.tsx'
import { TimingTower } from '../components/TimingTower.tsx'
import { sessionTitle } from '../replay/format/sessionTitle.ts'
import { useReplaySocket } from '../replay/state/useReplaySocket.ts'

/** Route `/session/:sessionKey`. Validates the URL param, then mounts the replay for that key. */
function ReplayPage() {
  const { sessionKey } = useParams()
  const key = Number(sessionKey)
  if (!Number.isInteger(key) || key <= 0) {
    return (
      <main className="flex h-screen flex-col items-center justify-center gap-3 bg-neutral-950 text-neutral-100">
        <p>Invalid session.</p>
        <Link to="/replays" className="text-sm text-neutral-400 underline">
          Back to replays
        </Link>
      </main>
    )
  }
  // `key` remounts the replay (fresh socket + state) when navigating between sessions.
  return <Replay key={key} sessionKey={key} />
}

function Replay({ sessionKey }: { sessionKey: number }) {
  const { state, play, pause, setSpeed, seek } = useReplaySocket(sessionKey)
  const didInitialSeek = useRef(false)

  // OpenF1 initial positions arrive ~1h before date_start. Jump to session_start once
  // so the tower is populated and we skip the dead time.
  const { startMs } = state.bounds
  useEffect(() => {
    if (state.status === 'open' && startMs !== null && !didInitialSeek.current) {
      didInitialSeek.current = true
      seek(new Date(startMs))
    }
  }, [state.status, startMs, seek])

  // Fixed-height page (no scrolling): tower on the left, centre reserved for the track map,
  // bottom bar reserved for the replay controls.
  return (
    <main className="flex h-screen flex-col overflow-hidden bg-neutral-950 text-neutral-100">
      <header className="flex shrink-0 items-center gap-4 px-4 py-2 text-sm font-semibold">
        <Link to="/replays" className="font-normal text-neutral-400 hover:text-neutral-100">
          ← Replays
        </Link>
        <span>{sessionTitle(state.sessionInfo, sessionKey)}</span>
      </header>
      <div className="flex min-h-0 flex-1 gap-4 px-4">
        <aside className="shrink-0">
          <LapCounter lap={state.lap} totalLaps={state.totalLaps} />
          <TimingTower
            rows={state.tower}
            status={state.status}
            error={state.error}
            speed={state.clock?.speed}
            seekEpoch={state.seekEpoch}
          />
        </aside>
        <section aria-label="Track map" className="min-w-0 flex-1" />
      </div>
      <footer aria-label="Replay controls" className="h-16 shrink-0 px-4">
        <ReplayControls
          status={state.status}
          clock={state.clock}
          bounds={state.bounds}
          seekEpoch={state.seekEpoch}
          onPlay={play}
          onPause={pause}
          onSetSpeed={setSpeed}
          onSeek={seek}
        />
      </footer>
    </main>
  )
}

export default ReplayPage
