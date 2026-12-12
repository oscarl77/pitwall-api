import { describe, expect, it } from 'vitest'
import { formatElapsed } from './formatElapsed.ts'

describe('formatElapsed', () => {
  it.each([
    [0, '0:00:00'],
    [5_000, '0:00:05'],
    [3_725_000, '1:02:05'],
    [7_200_000, '2:00:00'],
    [-4_000, '0:00:00'],
  ])('%i ms -> %s', (ms, out) => expect(formatElapsed(ms)).toBe(out))
})
