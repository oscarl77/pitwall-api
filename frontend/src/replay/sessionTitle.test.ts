import { describe, expect, it } from 'vitest'
import { sessionTitle } from './sessionTitle.ts'

describe('sessionTitle', () => {
  it('joins name, circuit and year', () => {
    expect(sessionTitle({ name: 'Race', circuit: 'Spa-Francorchamps', year: 2026 }, 1)).toBe(
      'Race · Spa-Francorchamps · 2026',
    )
  })
  it('skips missing parts', () => {
    expect(sessionTitle({ name: null, circuit: 'Monza', year: 2026 }, 1)).toBe('Monza · 2026')
  })
  it('falls back to the session key before data arrives', () => {
    expect(sessionTitle({ name: null, circuit: null, year: null }, 11334)).toBe('Session 11334')
  })
})
