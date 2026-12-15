// Wire contract for /replay/ws/{session_key}.
// Mirrors app/schemas/replay.py. Field names are snake_case as sent by the server.

export interface TimingTowerRow {
  position: number | null
  driver_number: number
  acronym: string | null
  team_name: string | null
  team_colour: string | null
}

export type SnapshotReason =
  | 'init'
  | 'tick'
  | 'seek'
  | 'play'
  | 'pause'
  | 'set_speed'

export interface ClockState {
  current_time: string // ISO-8601 UTC
  is_paused: boolean
  speed: number
}

export interface CursorState {
  index: number
  total_events: number
}

export interface SnapshotMessage {
  type: 'snapshot'
  seq: number
  seek_epoch: number
  session_key: number
  reason: SnapshotReason
  clock: ClockState
  cursor: CursorState
  session_start: string | null
  session_end: string | null
  session_name: string | null
  circuit_short_name: string | null
  year: number | null
  // Race lap in progress (leader's lap). null before lap 1 or when the session has no lap data.
  lap: number | null
  total_laps: number | null
  // null = "unchanged since last snapshot"; array (possibly empty) = full replacement.
  projections: { timing_tower: TimingTowerRow[] | null }
}

export interface ErrorMessage {
  type: 'error'
  code: string // e.g. SESSION_NOT_FOUND, INVALID_COMMAND
  message: string
}

export type ServerMessage = SnapshotMessage | ErrorMessage

export type ClientCommand =
  | { type: 'play'; cmd_id?: string }
  | { type: 'pause'; cmd_id?: string }
  | { type: 'set_speed'; speed: number; cmd_id?: string }
  | {
      type: 'seek'
      target_time: string
      client_seek_id?: number
      cmd_id?: string
    }
