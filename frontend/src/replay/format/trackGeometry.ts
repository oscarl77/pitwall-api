import type { Point } from '../../api/track.ts'

export interface TrackGeometry {
  /** SVG path for the closed circuit, already flipped into screen orientation. */
  path: string
  viewBox: string
  /** Stroke width of the road, scaled to the circuit's size. */
  roadWidth: number
  /** Short bar across the track at the start/finish line. */
  startLine: { x1: number; y1: number; x2: number; y2: number }
}

/**
 * Turns outline points into everything the SVG needs.
 *
 * OpenF1's y axis grows upwards while SVG's grows downwards, so y is negated. Without that
 * every circuit would be mirrored (checked against known driving directions, e.g. Spa clockwise,
 * Baku anticlockwise).
 */
export function trackGeometry(points: Point[]): TrackGeometry | null {
  if (points.length < 3) return null

  const pts = points.map(([x, y]): Point => [x, -y])
  const xs = pts.map((p) => p[0])
  const ys = pts.map((p) => p[1])
  const minX = Math.min(...xs)
  const minY = Math.min(...ys)
  const width = Math.max(...xs) - minX
  const height = Math.max(...ys) - minY
  const extent = Math.max(width, height) || 1

  const roadWidth = extent * 0.016
  const pad = extent * 0.06 + roadWidth

  // Direction of travel at the line: look a couple of samples ahead to ignore jitter.
  const [x0, y0] = pts[0]
  const [x1, y1] = pts[Math.min(2, pts.length - 1)]
  const length = Math.hypot(x1 - x0, y1 - y0) || 1
  const nx = -(y1 - y0) / length
  const ny = (x1 - x0) / length
  const half = roadWidth * 1.4

  return {
    path: `M${pts.map(([x, y]) => `${x} ${y}`).join(' L')} Z`,
    viewBox: `${minX - pad} ${minY - pad} ${width + 2 * pad} ${height + 2 * pad}`,
    roadWidth,
    startLine: { x1: x0 - nx * half, y1: y0 - ny * half, x2: x0 + nx * half, y2: y0 + ny * half },
  }
}
