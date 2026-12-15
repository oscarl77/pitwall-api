import type { Remote } from '../api/useRemote.ts'
import type { TrackOutline } from '../api/track.ts'
import { trackGeometry } from '../replay/format/trackGeometry.ts'

/** The circuit layout as an SVG. Falls back to a short message when there is no outline. */
export function TrackMap({ outline }: { outline: Remote<TrackOutline | null> }) {
  const geometry =
    outline.status === 'ready' && outline.data ? trackGeometry(outline.data.points) : null

  if (!geometry) {
    return (
      <p role="status" className="text-sm text-neutral-600">
        {outline.status === 'loading' ? 'Loading track…' : 'Track map unavailable'}
      </p>
    )
  }

  const { path, viewBox, roadWidth, startLine } = geometry
  return (
    <svg
      role="img"
      aria-label="Track layout"
      viewBox={viewBox}
      preserveAspectRatio="xMidYMid meet"
      className="size-full"
    >
      {/* Road: a light edge with a dark core on top gives an outlined-tarmac look. */}
      <path
        d={path}
        fill="none"
        stroke="#525252"
        strokeWidth={roadWidth}
        strokeLinejoin="round"
        strokeLinecap="round"
      />
      <path
        d={path}
        fill="none"
        stroke="#0a0a0a"
        strokeWidth={roadWidth * 0.6}
        strokeLinejoin="round"
        strokeLinecap="round"
      />
      <line
        {...startLine}
        stroke="#fafafa"
        strokeWidth={roadWidth * 0.35}
        data-testid="start-line"
      />
    </svg>
  )
}
