import type { ServerMessage, TimingTowerRow } from '../protocol/types.ts'

export type ConnectionStatus = 'connecting' | 'open' | 'closed' | 'error'

export interface ReplayClockState {
  /** Session time (epoch ms) at the moment the snapshot was received. */
  sessionTimeMs: number
  isPaused: boolean
  speed: number
  /** Local wall-clock (epoch ms) when this clock was received; for interpolation. */
  receivedAtMs: number
}

export interface SessionInfo {
  name: string | null
  circuit: string | null
  year: number | null
}

export interface ReplayState {
  status: ConnectionStatus
  error: { code: string; message: string } | null
  lastSeq: number
  seekEpoch: number
  tower: TimingTowerRow[]
  clock: ReplayClockState | null
  cursor: { index: number; totalEvents: number } | null
  bounds: { startMs: number | null; endMs: number | null }
  sessionInfo: SessionInfo
  /** Current race lap (null before lap 1 / no lap data) and the race distance. */
  lap: number | null
  totalLaps: number | null
}

export const initialState: ReplayState = {
  status: 'connecting',
  error: null,
  lastSeq: 0,
  seekEpoch: 0,
  tower: [],
  clock: null,
  cursor: null,
  bounds: { startMs: null, endMs: null },
  sessionInfo: { name: null, circuit: null, year: null },
  lap: null,
  totalLaps: null,
}

export type ReplayAction =
  | { type: 'connecting' }
  | { type: 'open' }
  | { type: 'closed' }
  | { type: 'socket_error' }
  | { type: 'message'; message: ServerMessage; receivedAtMs: number }

/** Same ordering the server uses: null positions last, then position, then driver number. */
export function sortTower(rows: TimingTowerRow[]): TimingTowerRow[] {
  return [...rows].sort((a, b) => {
    const an = a.position === null ? 1 : 0
    const bn = b.position === null ? 1 : 0
    if (an !== bn) return an - bn
    if (a.position !== b.position) return (a.position ?? 0) - (b.position ?? 0)
    return a.driver_number - b.driver_number
  })
}

export function replayReducer(
  state: ReplayState,
  action: ReplayAction,
): ReplayState {
  switch (action.type) {
    case 'connecting':
      // New socket = new server-side session (seq restarts at 1): full reset.
      return initialState
    case 'open':
      return { ...state, status: 'open' }
    case 'closed':
      // Keep 'error' so a SESSION_NOT_FOUND message isn't masked by the close that follows.
      return state.status === 'error' ? state : { ...state, status: 'closed' }
    case 'socket_error':
      return { ...state, status: 'error' }
    case 'message': {
      const msg = action.message
      if (msg.type === 'error') {
        return {
          ...state,
          status: 'error',
          error: { code: msg.code, message: msg.message },
        }
      }
      if (msg.seq <= state.lastSeq || msg.seek_epoch < state.seekEpoch) {
        return state // stale or duplicate
      }
      const clockMs = Date.parse(msg.clock.current_time)
      const towerRows = msg.projections.timing_tower
      const startMs = msg.session_start
        ? Date.parse(msg.session_start)
        : (state.bounds.startMs ?? (msg.reason === 'init' ? clockMs : null))
      return {
        ...state,
        lastSeq: msg.seq,
        seekEpoch: msg.seek_epoch,
        tower: towerRows === null ? state.tower : sortTower(towerRows),
        clock: {
          sessionTimeMs: clockMs,
          isPaused: msg.clock.is_paused,
          speed: msg.clock.speed,
          receivedAtMs: action.receivedAtMs,
        },
        cursor: {
          index: msg.cursor.index,
          totalEvents: msg.cursor.total_events,
        },
        // Sent on every snapshot; keep the last known value if one is ever missing.
        sessionInfo: {
          name: msg.session_name ?? state.sessionInfo.name,
          circuit: msg.circuit_short_name ?? state.sessionInfo.circuit,
          year: msg.year ?? state.sessionInfo.year,
        },
        // lap is sent on every snapshot and legitimately goes back to null when seeking before the start.
        lap: msg.lap,
        totalLaps: msg.total_laps ?? state.totalLaps,
        bounds: {
          startMs,
          endMs: msg.session_end
            ? Date.parse(msg.session_end)
            : state.bounds.endMs,
        },
      }
    }
  }
}
