import { describe, expect, it } from 'vitest'
import { shortDate } from './shortDate.ts'

describe('shortDate', () => {
  it('formats an ISO timestamp as day + short month (UTC)', () => {
    expect(shortDate('2026-07-19T23:30:00Z')).toBe('19 Jul')
  })

  it('returns an empty string for missing or invalid input', () => {
    expect(shortDate(null)).toBe('')
    expect(shortDate('not a date')).toBe('')
  })
})
