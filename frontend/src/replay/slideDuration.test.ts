import { describe, expect, it } from 'vitest'
import { slideDurationMs } from './slideDuration.ts'

describe('slideDurationMs', () => {
  it.each([
    [1, 700],
    [4, 500],
    [10, 500],
    [30, 300],
    [60, 300],
  ])('%ix -> %ims', (speed, ms) => expect(slideDurationMs(speed)).toBe(ms))
})
