import { describe, expect, it } from 'vitest'
import { snapshot, row } from '../../test/fixtures.ts'
import { parseServerMessage } from './parse.ts'

describe('parseServerMessage', () => {
  it('parses a valid snapshot', () => {
    const snap = snapshot({ tower: [row(1, 4), row(null, 81)] })
    expect(parseServerMessage(JSON.stringify(snap))).toEqual(snap)
  })

  it('keeps a null tower (unchanged) distinct from an empty one', () => {
    const nul = parseServerMessage(JSON.stringify(snapshot({ tower: null })))
    const empty = parseServerMessage(JSON.stringify(snapshot({ tower: [] })))
    expect(nul?.type === 'snapshot' && nul.projections.timing_tower).toBeNull()
    expect(empty?.type === 'snapshot' && empty.projections.timing_tower).toEqual([])
  })

  it('defaults missing session bounds and driver metadata to null', () => {
    const raw = JSON.parse(JSON.stringify(snapshot({ tower: [row(1, 4)] })))
    delete raw.session_start
    delete raw.session_end
    delete raw.projections.timing_tower[0].team_colour
    const msg = parseServerMessage(JSON.stringify(raw))
    expect(msg?.type === 'snapshot' && msg.session_start).toBeNull()
    expect(msg?.type === 'snapshot' && msg.projections.timing_tower?.[0].team_colour).toBeNull()
  })

  it('reads session name, circuit and year, defaulting to null', () => {
    const msg = parseServerMessage(JSON.stringify(snapshot()))
    expect(msg).toMatchObject({ session_name: 'Race', circuit_short_name: 'Spa-Francorchamps', year: 2026 })
    const raw = JSON.parse(JSON.stringify(snapshot()))
    delete raw.session_name
    delete raw.year
    expect(parseServerMessage(JSON.stringify(raw))).toMatchObject({ session_name: null, year: null })
  })

  it('parses error messages', () => {
    expect(
      parseServerMessage(
        JSON.stringify({ type: 'error', code: 'SESSION_NOT_FOUND', message: 'nope' }),
      ),
    ).toEqual({ type: 'error', code: 'SESSION_NOT_FOUND', message: 'nope' })
  })

  it.each([
    ['invalid JSON', '{nope'],
    ['non-string frame', 42],
    ['array', '[]'],
    ['unknown type', JSON.stringify({ type: 'hello' })],
    ['unknown reason', JSON.stringify({ ...snapshot(), reason: 'boom' })],
    ['bad clock time', JSON.stringify({ ...snapshot(), clock: { current_time: 'x', is_paused: true, speed: 1 } })],
    ['malformed row', JSON.stringify(snapshot({ tower: [{ driver_number: 'a' } as never] }))],
    ['error missing message', JSON.stringify({ type: 'error', code: 'X' })],
  ])('returns null for %s', (_name, raw) => {
    expect(parseServerMessage(raw)).toBeNull()
  })

  it('parses lap fields, defaulting to null when the server omits them', () => {
    const withLap = parseServerMessage(JSON.stringify(snapshot({ lap: 23, total_laps: 44 })))
    expect(withLap?.type === 'snapshot' && [withLap.lap, withLap.total_laps]).toEqual([23, 44])

    const raw = JSON.parse(JSON.stringify(snapshot({ lap: 5, total_laps: 44 })))
    delete raw.lap
    delete raw.total_laps
    const without = parseServerMessage(JSON.stringify(raw))
    expect(without?.type === 'snapshot' && [without.lap, without.total_laps]).toEqual([null, null])
  })
})
