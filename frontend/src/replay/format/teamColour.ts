export const FALLBACK_TEAM_COLOUR = '#6b7280'

/** Server sends hex without '#' (e.g. "3671C6"). Returns "#RRGGBB", or a neutral grey if missing/invalid. */
export function teamColour(raw: string | null | undefined): string {
  const m = /^#?([0-9a-f]{6})$/i.exec((raw ?? '').trim())
  return m ? `#${m[1].toUpperCase()}` : FALLBACK_TEAM_COLOUR
}
