import type { SnapshotMessage, TimingTowerRow } from '../replay/protocol/types.ts'

export const START = '2025-03-16T03:55:00Z'
export const END = '2025-03-16T05:10:00Z'

export const row = (
  position: number | null,
  driver_number: number,
  extra: Partial<TimingTowerRow> = {},
): TimingTowerRow => ({
  position,
  driver_number,
  acronym: `D${driver_number}`,
  team_name: 'Team',
  team_colour: '3671C6',
  ...extra,
})

/** Builds a snapshot shaped like the real server output (see tests/replay/test_replay_ws_integration.py). */
export function snapshot(
  overrides: Partial<SnapshotMessage> & {
    tower?: TimingTowerRow[] | null
    paused?: boolean
    speed?: number
    time?: string
  } = {},
): SnapshotMessage {
  const { tower, paused, speed, time, ...rest } = overrides
  return {
    type: 'snapshot',
    seq: 1,
    seek_epoch: 0,
    session_key: 11334,
    reason: 'init',
    clock: {
      current_time: time ?? START,
      is_paused: paused ?? true,
      speed: speed ?? 1,
    },
    cursor: { index: 0, total_events: 100 },
    session_start: START,
    session_end: END,
    session_name: 'Race',
    circuit_short_name: 'Spa-Francorchamps',
    year: 2026,
    lap: null,
    total_laps: null,
    projections: { timing_tower: tower === undefined ? [] : tower },
    ...rest,
  }
}
