import { describe, expect, it } from 'vitest'
import { row, snapshot, START, END } from '../../test/fixtures.ts'
import type { SnapshotMessage } from '../protocol/types.ts'
import {
  initialState,
  replayReducer,
  sortTower,
  type ReplayState,
} from './reducer.ts'

const apply = (state: ReplayState, message: SnapshotMessage, at = 1000) =>
  replayReducer(state, { type: 'message', message, receivedAtMs: at })

describe('replayReducer snapshots', () => {
  it('applies init: empty tower, clock, bounds', () => {
    const s = apply(initialState, snapshot(), 5000)
    expect(s.tower).toEqual([])
    expect(s.lastSeq).toBe(1)
    expect(s.clock).toEqual({
      sessionTimeMs: Date.parse(START),
      isPaused: true,
      speed: 1,
      receivedAtMs: 5000,
    })
    expect(s.cursor).toEqual({ index: 0, totalEvents: 100 })
    expect(s.bounds).toEqual({ startMs: Date.parse(START), endMs: Date.parse(END) })
  })

  it('falls back to the init clock time when session_start is null, and leaves end null', () => {
    const s = apply(
      initialState,
      snapshot({ session_start: null, session_end: null, time: '2025-03-16T04:00:00Z' }),
    )
    expect(s.bounds).toEqual({ startMs: Date.parse('2025-03-16T04:00:00Z'), endMs: null })
  })

  it('stores session info and keeps it if a later snapshot omits it', () => {
    let s = apply(initialState, snapshot())
    expect(s.sessionInfo).toEqual({ name: 'Race', circuit: 'Spa-Francorchamps', year: 2026 })
    s = apply(s, snapshot({ seq: 2, reason: 'play', session_name: null, circuit_short_name: null, year: null }))
    expect(s.sessionInfo).toEqual({ name: 'Race', circuit: 'Spa-Francorchamps', year: 2026 })
  })

  it('replaces the tower with an array and keeps it on null', () => {
    let s = apply(initialState, snapshot({ tower: [row(1, 4), row(2, 81)] }))
    s = apply(s, snapshot({ seq: 2, reason: 'play', paused: false, tower: null }))
    expect(s.tower.map((r) => r.driver_number)).toEqual([4, 81])
    expect(s.clock?.isPaused).toBe(false)
    s = apply(s, snapshot({ seq: 3, reason: 'tick', tower: [row(1, 81), row(2, 4)] }))
    expect(s.tower.map((r) => r.driver_number)).toEqual([81, 4])
  })

  it('a seek with [] clears the tower and advances the epoch', () => {
    let s = apply(initialState, snapshot({ tower: [row(1, 4)] }))
    s = apply(s, snapshot({ seq: 2, seek_epoch: 1, reason: 'seek', tower: [] }))
    expect(s.tower).toEqual([])
    expect(s.seekEpoch).toBe(1)
  })

  it('drops duplicate and out-of-order seq', () => {
    const s1 = apply(initialState, snapshot({ seq: 5, tower: [row(1, 4)] }))
    expect(apply(s1, snapshot({ seq: 5, tower: [row(1, 99)] }))).toBe(s1)
    expect(apply(s1, snapshot({ seq: 4, tower: [row(1, 99)] }))).toBe(s1)
  })

  it('drops snapshots from an older seek epoch even with a higher seq', () => {
    const s1 = apply(initialState, snapshot({ seq: 3, seek_epoch: 2 }))
    expect(apply(s1, snapshot({ seq: 4, seek_epoch: 1, reason: 'tick', tower: [row(1, 7)] }))).toBe(s1)
  })

  it('sorts null positions last, then by position, then driver number', () => {
    const sorted = sortTower([row(null, 1), row(2, 44), row(2, 4), row(1, 81)])
    expect(sorted.map((r) => r.driver_number)).toEqual([81, 4, 44, 1])
  })

  it('does not mutate the input array when sorting', () => {
    const input = [row(2, 4), row(1, 81)]
    sortTower(input)
    expect(input.map((r) => r.driver_number)).toEqual([4, 81])
  })
})

describe('replayReducer connection + errors', () => {
  it('tracks open / closed', () => {
    let s = replayReducer(initialState, { type: 'open' })
    expect(s.status).toBe('open')
    s = replayReducer(s, { type: 'closed' })
    expect(s.status).toBe('closed')
  })

  it('stores server errors and keeps error status through the following close', () => {
    let s = replayReducer(initialState, {
      type: 'message',
      message: { type: 'error', code: 'SESSION_NOT_FOUND', message: 'No position_events' },
      receivedAtMs: 0,
    })
    expect(s.status).toBe('error')
    expect(s.error).toEqual({ code: 'SESSION_NOT_FOUND', message: 'No position_events' })
    s = replayReducer(s, { type: 'closed' })
    expect(s.status).toBe('error')
  })

  it('resets everything on connecting (server seq restarts per socket)', () => {
    const s1 = apply(initialState, snapshot({ seq: 9, tower: [row(1, 4)] }))
    const s2 = replayReducer(s1, { type: 'connecting' })
    expect(s2).toEqual(initialState)
    expect(apply(s2, snapshot({ seq: 1 })).lastSeq).toBe(1)
  })

  it('tracks the lap, letting it fall back to null when seeking before the start', () => {
    let s = apply(initialState, snapshot({ seq: 1, lap: 12, total_laps: 44 }))
    expect([s.lap, s.totalLaps]).toEqual([12, 44])

    s = apply(s, snapshot({ seq: 2, seek_epoch: 1, reason: 'seek', lap: null, total_laps: 44 }))
    expect(s.lap).toBeNull()
    expect(s.totalLaps).toBe(44)
  })

  it('keeps the last known total laps if a snapshot omits it', () => {
    let s = apply(initialState, snapshot({ seq: 1, lap: 1, total_laps: 44 }))
    s = apply(s, snapshot({ seq: 2, lap: 2, total_laps: null }))
    expect(s.totalLaps).toBe(44)
  })
})
