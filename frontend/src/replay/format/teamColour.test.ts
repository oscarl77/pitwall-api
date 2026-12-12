import { describe, expect, it } from 'vitest'
import { FALLBACK_TEAM_COLOUR, teamColour } from './teamColour.ts'

describe('teamColour', () => {
  it.each([
    ['3671C6', '#3671C6'],
    ['#3671c6', '#3671C6'],
    ['  00d7b6 ', '#00D7B6'],
  ])('normalises %s', (input, out) => expect(teamColour(input)).toBe(out))

  it.each([null, undefined, '', 'blue', '12345', '#GGGGGG'])(
    'falls back for %s',
    (input) => expect(teamColour(input)).toBe(FALLBACK_TEAM_COLOUR),
  )
})
