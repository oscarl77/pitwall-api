import type { SessionInfo } from '../state/reducer.ts'

/** "Race · Spa-Francorchamps · 2026", skipping missing parts; falls back to "Session {key}". */
export function sessionTitle(info: SessionInfo, sessionKey: number): string {
  const parts = [info.name, info.circuit, info.year?.toString() ?? null].filter(
    (p): p is string => !!p,
  )
  return parts.length > 0 ? parts.join(' · ') : `Session ${sessionKey}`
}
