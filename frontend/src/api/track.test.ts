import { afterEach, describe, expect, it, vi } from 'vitest'
import { fetchTrackOutline } from './track.ts'

const respond = (status: number, body?: unknown) =>
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(body === undefined ? null : JSON.stringify(body), { status })),
  )

afterEach(() => vi.unstubAllGlobals())

const GOOD = {
  circuit_key: 7,
  year: 2026,
  session_key: 11334,
  points: [[0, 0], [1, 1], [2, 0]],
}

describe('fetchTrackOutline', () => {
  it('returns the outline and requests the right URL', async () => {
    respond(200, GOOD)
    const outline = await fetchTrackOutline(11334)
    expect(outline?.points).toEqual(GOOD.points)
    expect(vi.mocked(fetch).mock.calls[0][0]).toBe('/api/tracks/11334')
  })

  it('returns null for a 404 (no outline for this circuit)', async () => {
    respond(404)
    expect(await fetchTrackOutline(1)).toBeNull()
  })

  it('returns null for an unusable payload', async () => {
    respond(200, { ...GOOD, points: [[0, 0]] })
    expect(await fetchTrackOutline(1)).toBeNull()
    respond(200, { ...GOOD, points: [[0, 'x'], [1, 1], [2, 2]] })
    expect(await fetchTrackOutline(1)).toBeNull()
  })

  it('still throws for real failures', async () => {
    respond(500)
    await expect(fetchTrackOutline(1)).rejects.toThrow('Request failed (500)')
  })
})
