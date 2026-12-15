import { useEffect, useRef, useState } from 'react'
import type { ConnectionStatus } from '../replay/state/reducer.ts'
import { slideDurationMs } from '../replay/format/slideDuration.ts'
import { teamColour } from '../replay/format/teamColour.ts'
import type { TimingTowerRow } from '../replay/protocol/types.ts'

export const ROW_HEIGHT_PX = 28
export const HIGHLIGHT_MS = 1000

type Move = 'gain' | 'loss'

interface TimingTowerProps {
  rows: TimingTowerRow[]
  status: ConnectionStatus
  error?: { code: string; message: string } | null
  /** Replay speed; shortens the slide at high speeds. */
  speed?: number
  /** Changes on every seek; rows snap into place instead of sliding. */
  seekEpoch?: number
}

function Placeholder({ children }: { children: string }) {
  return (
    <p role="status" className="w-64 px-4 py-6 text-sm text-neutral-500">
      {children}
    </p>
  )
}

/** Which drivers moved up/down between two row orders (by index, so null positions are fine). */
function diffMoves(prev: TimingTowerRow[], next: TimingTowerRow[]): Record<number, Move> {
  const before = new Map(prev.map((r, i) => [r.driver_number, i]))
  const moves: Record<number, Move> = {}
  next.forEach((r, i) => {
    const was = before.get(r.driver_number)
    if (was !== undefined && was !== i) moves[r.driver_number] = i < was ? 'gain' : 'loss'
  })
  return moves
}

/** Fixed-width slot (so rows don't shift) holding a chevron at the right of a row while a driver has just moved. */
function MoveIndicator({ move }: { move: Move | undefined }) {
  return (
    <span className="flex w-4 justify-center">
      {move && (
        <svg
          role="img"
          aria-label={move === 'gain' ? 'Gained a place' : 'Lost a place'}
          viewBox="0 0 16 16"
          className={`tower-chevron size-4 fill-none stroke-[2.5] ${
            move === 'gain' ? 'stroke-green-500' : 'stroke-red-500'
          }`}
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d={move === 'gain' ? 'M3.5 10.5 8 6l4.5 4.5' : 'M3.5 5.5 8 10l4.5-4.5'} />
        </svg>
      )}
    </span>
  )
}

export function TimingTower({ rows, status, error, speed = 1, seekEpoch = 0 }: TimingTowerProps) {
  // Derive "what changed since last render" during render (React's documented pattern),
  // so the highlight and the snap apply to the very render that moves the rows.
  const [prevRows, setPrevRows] = useState(rows)
  const [prevEpoch, setPrevEpoch] = useState(seekEpoch)
  const [moves, setMoves] = useState<Record<number, Move>>({})
  // True when the most recent row change came from a seek.
  const [snap, setSnap] = useState(false)
  const epochChanged = seekEpoch !== prevEpoch

  if (rows !== prevRows || epochChanged) {
    setPrevRows(rows)
    setPrevEpoch(seekEpoch)
    // A seek is a jump, not a race event: snap and don't highlight.
    setSnap(epochChanged)
    setMoves(epochChanged ? {} : diffMoves(prevRows, rows))
  }

  const hasMoves = Object.keys(moves).length > 0
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  useEffect(() => {
    if (!hasMoves) return
    clearTimeout(timer.current)
    timer.current = setTimeout(() => setMoves({}), HIGHLIGHT_MS)
    return () => clearTimeout(timer.current)
  }, [moves, hasMoves])

  if (status === 'error') {
    return <Placeholder>{error ? `Error: ${error.message}` : 'Connection error'}</Placeholder>
  }
  if (status === 'connecting' && rows.length === 0) {
    return <Placeholder>Connecting…</Placeholder>
  }
  if (rows.length === 0) {
    return (
      <Placeholder>
        {status === 'closed' ? 'Connection closed' : 'Waiting for positions…'}
      </Placeholder>
    )
  }

  const duration = snap ? 0 : slideDurationMs(speed)

  // Rows are absolutely positioned and moved with a transform, keyed by driver,
  // so a position change animates instead of re-mounting.
  return (
    <ol
      aria-label="Timing tower"
      className="relative w-64"
      style={{ height: rows.length * ROW_HEIGHT_PX }}
    >
      {rows.map((r, i) => {
        const move = moves[r.driver_number]
        return (
          <li
            key={r.driver_number}
            data-testid={`row-${r.driver_number}`}
            data-move={move}
            className="tower-row absolute inset-x-0 flex items-center gap-2 border-b border-neutral-800/70 bg-neutral-900 px-3 text-xs transition-transform ease-in-out"
            style={{
              height: ROW_HEIGHT_PX,
              transform: `translateY(${i * ROW_HEIGHT_PX}px)`,
              transitionDuration: `${duration}ms`,
            }}
          >
            <span className="w-5 text-right font-bold tabular-nums text-neutral-300">{r.position ?? '–'}</span>
            <span
              data-testid="team-colour"
              className="h-5 w-1 rounded-full"
              style={{ backgroundColor: teamColour(r.team_colour) }}
              title={r.team_name ?? undefined}
            />
            <span className="w-12 font-semibold tracking-wide">
              {r.acronym ?? `#${r.driver_number}`}
            </span>
            <span className="flex-1 truncate text-neutral-500">{r.team_name ?? ''}</span>
            <MoveIndicator move={move} />
          </li>
        )
      })}
    </ol>
  )
}
