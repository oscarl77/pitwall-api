import { useEffect, useRef } from 'react'
import { TimingTower } from './components/TimingTower.tsx'
import { useReplaySocket } from './replay/useReplaySocket.ts'

const SESSION_KEY = 11334

function App() {
  const { state, seek } = useReplaySocket(SESSION_KEY)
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
  // bottom bar reserved for the replay controls (Slice 3).
  return (
    <main className="flex h-screen flex-col overflow-hidden bg-neutral-950 text-neutral-100">
      <header className="shrink-0 px-4 py-2 text-sm font-semibold">
        Session {SESSION_KEY}
      </header>
      <div className="flex min-h-0 flex-1 gap-4 px-4">
        <aside className="shrink-0">
          <TimingTower rows={state.tower} status={state.status} error={state.error} />
        </aside>
        <section aria-label="Track map" className="min-w-0 flex-1" />
      </div>
      <footer aria-label="Replay controls" className="h-16 shrink-0 px-4" />
    </main>
  )
}

export default App
