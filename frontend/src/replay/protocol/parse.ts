import type {
  ServerMessage,
  SnapshotMessage,
  SnapshotReason,
  TimingTowerRow,
} from './types.ts'

const REASONS: readonly SnapshotReason[] = [
  'init',
  'tick',
  'seek',
  'play',
  'pause',
  'set_speed',
]

type Obj = Record<string, unknown>

const isObj = (v: unknown): v is Obj =>
  typeof v === 'object' && v !== null && !Array.isArray(v)
const isNum = (v: unknown): v is number =>
  typeof v === 'number' && Number.isFinite(v)
const isStrOrNull = (v: unknown): v is string | null =>
  v === null || typeof v === 'string'

function parseRow(v: unknown): TimingTowerRow | null {
  if (!isObj(v) || !isNum(v.driver_number)) return null
  if (v.position !== null && !isNum(v.position)) return null
  return {
    position: v.position as number | null,
    driver_number: v.driver_number,
    acronym: isStrOrNull(v.acronym) ? v.acronym : null,
    team_name: isStrOrNull(v.team_name) ? v.team_name : null,
    team_colour: isStrOrNull(v.team_colour) ? v.team_colour : null,
  }
}

function parseSnapshot(o: Obj): SnapshotMessage | null {
  const { clock, cursor, projections } = o
  if (
    !isNum(o.seq) ||
    !isNum(o.seek_epoch) ||
    !isNum(o.session_key) ||
    typeof o.reason !== 'string' ||
    !REASONS.includes(o.reason as SnapshotReason)
  )
    return null
  if (
    !isObj(clock) ||
    typeof clock.current_time !== 'string' ||
    Number.isNaN(Date.parse(clock.current_time)) ||
    typeof clock.is_paused !== 'boolean' ||
    !isNum(clock.speed)
  )
    return null
  if (!isObj(cursor) || !isNum(cursor.index) || !isNum(cursor.total_events))
    return null
  if (!isObj(projections)) return null

  let tower: TimingTowerRow[] | null = null
  const rawTower = projections.timing_tower
  if (Array.isArray(rawTower)) {
    tower = []
    for (const r of rawTower) {
      const row = parseRow(r)
      if (!row) return null
      tower.push(row)
    }
  } else if (rawTower !== null && rawTower !== undefined) {
    return null
  }

  return {
    type: 'snapshot',
    seq: o.seq,
    seek_epoch: o.seek_epoch,
    session_key: o.session_key,
    reason: o.reason as SnapshotReason,
    clock: {
      current_time: clock.current_time,
      is_paused: clock.is_paused,
      speed: clock.speed,
    },
    cursor: { index: cursor.index, total_events: cursor.total_events },
    session_start: typeof o.session_start === 'string' ? o.session_start : null,
    session_end: typeof o.session_end === 'string' ? o.session_end : null,
    session_name: typeof o.session_name === 'string' ? o.session_name : null,
    circuit_short_name:
      typeof o.circuit_short_name === 'string' ? o.circuit_short_name : null,
    year: isNum(o.year) ? o.year : null,
    lap: isNum(o.lap) ? o.lap : null,
    total_laps: isNum(o.total_laps) ? o.total_laps : null,
    projections: { timing_tower: tower },
  }
}

/** Parse a raw WebSocket frame. Returns null for anything we don't understand. */
export function parseServerMessage(raw: unknown): ServerMessage | null {
  if (typeof raw !== 'string') return null
  let data: unknown
  try {
    data = JSON.parse(raw)
  } catch {
    return null
  }
  if (!isObj(data)) return null
  if (data.type === 'snapshot') return parseSnapshot(data)
  if (
    data.type === 'error' &&
    typeof data.code === 'string' &&
    typeof data.message === 'string'
  )
    return { type: 'error', code: data.code, message: data.message }
  return null
}
