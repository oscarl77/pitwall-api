import { describe, expect, it } from 'vitest'
import type { Point } from '../../api/track.ts'
import { trackGeometry } from './trackGeometry.ts'

const SQUARE: Point[] = [
  [0, 0],
  [50, 0],
  [100, 0],
  [100, 100],
  [0, 100],
]

describe('trackGeometry', () => {
  it('flips y into screen orientation and closes the path', () => {
    const g = trackGeometry(SQUARE)
    expect(g?.path).toBe('M0 0 L50 0 L100 0 L100 -100 L0 -100 Z')
  })

  it('returns a view box that fits every point with padding', () => {
    const [x, y, w, h] = trackGeometry(SQUARE)!.viewBox.split(' ').map(Number)
    expect(x).toBeLessThan(0)
    expect(y).toBeLessThan(-100)
    expect(x + w).toBeGreaterThan(100)
    expect(y + h).toBeGreaterThan(0)
  })

  it('puts the start/finish bar across the track, centred on the first point', () => {
    const { x1, y1, x2, y2 } = trackGeometry(SQUARE)!.startLine
    // The track leaves the line heading along +x, so the bar is vertical.
    expect(x1).toBeCloseTo(x2)
    expect(y1).not.toBeCloseTo(y2)
    expect((y1 + y2) / 2).toBeCloseTo(0)
    expect((x1 + x2) / 2).toBeCloseTo(0)
  })

  it('scales the road width with the size of the circuit', () => {
    const big = trackGeometry(SQUARE.map(([x, y]): Point => [x * 10, y * 10]))!
    expect(big.roadWidth).toBeCloseTo(trackGeometry(SQUARE)!.roadWidth * 10)
  })

  it('returns null when there are too few points', () => {
    expect(trackGeometry([[0, 0], [1, 1]])).toBeNull()
  })

  it('survives a degenerate outline without NaN', () => {
    const g = trackGeometry([[5, 5], [5, 5], [5, 5]])
    expect(g).not.toBeNull()
    expect(g!.viewBox.split(' ').every((n) => Number.isFinite(Number(n)))).toBe(true)
  })
})
