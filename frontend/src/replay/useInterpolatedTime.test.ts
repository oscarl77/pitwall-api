import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ReplayClockState } from './reducer.ts'
import { useInterpolatedTime } from './useInterpolatedTime.ts'

const T0 = Date.parse('2026-07-19T13:00:00Z')
const clock = (over: Partial<ReplayClockState> = {}): ReplayClockState => ({
  sessionTimeMs: T0,
  isPaused: false,
  speed: 1,
  receivedAtMs: Date.now(),
  ...over,
})

beforeEach(() => vi.useFakeTimers({ now: 1_000_000 }))
afterEach(() => vi.useRealTimers())

describe('useInterpolatedTime', () => {
  it('is null without a clock', () => {
    expect(renderHook(() => useInterpolatedTime(null, null, null)).result.current).toBeNull()
  })

  it('advances by wall time x speed while playing', () => {
    const c = clock({ speed: 4 })
    const { result } = renderHook(() => useInterpolatedTime(c, null, null))
    act(() => void vi.advanceTimersByTime(2000))
    expect(result.current).toBeCloseTo(T0 + 8000, -2)
  })

  it('does not move while paused', () => {
    const c = clock({ isPaused: true })
    const { result } = renderHook(() => useInterpolatedTime(c, null, null))
    act(() => void vi.advanceTimersByTime(5000))
    expect(result.current).toBe(T0)
  })

  it('clamps to the bounds', () => {
    const c = clock({ speed: 16 })
    const { result } = renderHook(() => useInterpolatedTime(c, T0, T0 + 3000))
    act(() => void vi.advanceTimersByTime(10_000))
    expect(result.current).toBe(T0 + 3000)
    const before = renderHook(() => useInterpolatedTime(clock({ sessionTimeMs: T0 - 5000, isPaused: true }), T0, T0 + 3000))
    expect(before.result.current).toBe(T0)
  })

  it('re-anchors when a new clock arrives', () => {
    let c = clock()
    const { result, rerender } = renderHook(() => useInterpolatedTime(c, null, null))
    act(() => void vi.advanceTimersByTime(3000))
    c = clock({ sessionTimeMs: T0 + 60_000, receivedAtMs: Date.now() })
    rerender()
    expect(result.current).toBeCloseTo(T0 + 60_000, -2)
  })
})
