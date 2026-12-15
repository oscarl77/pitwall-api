import { describe, expect, it } from 'vitest'
import { raceMeetings } from './meetings.ts'
import type { Meeting } from './meetings.ts'

const session = (session_key: number, session_name: string, session_type: string) => ({
  session_key,
  session_name,
  session_type,
  date_start: null,
})

const meeting = (meeting_key: number, sessions: Meeting['sessions']): Meeting => ({
  meeting_key,
  circuit_short_name: 'Spa-Francorchamps',
  country_name: 'Belgium',
  date_start: null,
  sessions,
})

describe('raceMeetings', () => {
  it('keeps race and sprint races, drops qualifying and sprint qualifying', () => {
    const result = raceMeetings([
      meeting(1, [
        session(1, 'Sprint Qualifying', 'Qualifying'),
        session(2, 'Sprint', 'Race'),
        session(3, 'Qualifying', 'Qualifying'),
        session(4, 'Race', 'Race'),
      ]),
    ])
    expect(result[0].sessions.map((s) => s.session_key)).toEqual([2, 4])
  })

  it('drops tracks that have no race', () => {
    const result = raceMeetings([
      meeting(1, [session(1, 'Qualifying', 'Qualifying')]),
      meeting(2, [session(2, 'Race', 'Race')]),
    ])
    expect(result.map((m) => m.meeting_key)).toEqual([2])
  })
})
