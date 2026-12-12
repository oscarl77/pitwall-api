import type { ConnectionStatus } from '../replay/reducer.ts'
import { teamColour } from '../replay/teamColour.ts'
import type { TimingTowerRow } from '../replay/types.ts'

export const ROW_HEIGHT_PX = 28

interface TimingTowerProps {
  rows: TimingTowerRow[]
  status: ConnectionStatus
  error?: { code: string; message: string } | null
}

function Placeholder({ children }: { children: string }) {
  return (
    <p role="status" className="px-4 py-6 text-sm text-neutral-400">
      {children}
    </p>
  )
}

export function TimingTower({ rows, status, error }: TimingTowerProps) {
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

  // Rows are absolutely positioned and moved with a transform, keyed by driver,
  // so a position change animates instead of re-mounting.
  return (
    <ol
      aria-label="Timing tower"
      className="relative w-64"
      style={{ height: rows.length * ROW_HEIGHT_PX }}
    >
      {rows.map((r, i) => (
        <li
          key={r.driver_number}
          data-testid={`row-${r.driver_number}`}
          className="absolute inset-x-0 flex items-center gap-3 border-b border-neutral-800 bg-neutral-900 px-3 text-xs transition-transform duration-500 ease-out"
          style={{ height: ROW_HEIGHT_PX, transform: `translateY(${i * ROW_HEIGHT_PX}px)` }}
        >
          <span className="w-6 text-right font-bold tabular-nums">
            {r.position ?? '–'}
          </span>
          <span
            data-testid="team-colour"
            className="h-4 w-1 rounded-sm"
            style={{ backgroundColor: teamColour(r.team_colour) }}
            title={r.team_name ?? undefined}
          />
          <span className="w-12 font-semibold tracking-wide">
            {r.acronym ?? `#${r.driver_number}`}
          </span>
          <span className="flex-1 truncate text-neutral-400">{r.team_name ?? ''}</span>
        </li>
      ))}
    </ol>
  )
}
