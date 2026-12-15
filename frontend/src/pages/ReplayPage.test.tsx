import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router'
import { FakeWebSocket } from '../test/FakeWebSocket.ts'
import { row, snapshot, START } from '../test/fixtures.ts'
import ReplayPage from './ReplayPage.tsx'

const TRACK = {
  circuit_key: 7,
  year: 2026,
  session_key: 11334,
  points: [[0, 0], [50, 0], [100, 0], [100, 100], [0, 100]],
}

function stubTrack(status: number) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(status === 200 ? JSON.stringify(TRACK) : null, { status })),
  )
}

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/session/:sessionKey" element={<ReplayPage />} />
      </Routes>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  FakeWebSocket.reset()
  vi.stubGlobal('WebSocket', FakeWebSocket)
  stubTrack(404)
})
afterEach(() => vi.unstubAllGlobals())

describe('ReplayPage', () => {
  it('seeks once to session_start after init, then renders the tower', () => {
    renderAt('/session/11334')
    const ws = FakeWebSocket.last
    act(() => ws.open())
    act(() => ws.emit(snapshot({ time: '2025-03-16T03:00:00Z' })))
    expect(ws.sent).toHaveLength(1)
    expect(ws.sent[0]).toMatchObject({ type: 'seek', target_time: new Date(START).toISOString() })

    act(() =>
      ws.emit(snapshot({ seq: 2, seek_epoch: 1, reason: 'seek', tower: [row(1, 12, { acronym: 'ANT' })] })),
    )
    expect(ws.sent).toHaveLength(1)
    expect(screen.getByText('ANT')).toBeInTheDocument()
  })

  it('shows a session key fallback, then the session title from the snapshot', () => {
    renderAt('/session/11334')
    expect(screen.getByRole('banner')).toHaveTextContent('Session 11334')
    const ws = FakeWebSocket.last
    act(() => ws.open())
    act(() => ws.emit(snapshot()))
    expect(screen.getByRole('banner')).toHaveTextContent('Race · Spa-Francorchamps · 2026')
  })

  it('wires the bottom controls to the socket', () => {
    renderAt('/session/11334')
    const ws = FakeWebSocket.last
    act(() => ws.open())
    act(() => ws.emit(snapshot()))
    ws.sent.length = 0 // ignore the initial auto-seek

    fireEvent.click(screen.getByRole('button', { name: 'Play' }))
    fireEvent.change(screen.getByRole('combobox', { name: 'Playback speed' }), { target: { value: '30' } })
    expect(ws.sent).toMatchObject([{ type: 'play' }, { type: 'set_speed', speed: 30 }])

    act(() => ws.emit(snapshot({ seq: 2, reason: 'play', paused: false, speed: 30, tower: null })))
    expect(screen.getByRole('button', { name: 'Pause' })).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Playback speed' })).toHaveValue('30')
  })

  it('opens a socket for the session key in the URL', () => {
    renderAt('/session/9999')
    expect(FakeWebSocket.last.url).toContain('/replay/ws/9999')
  })

  it('shows a message instead of connecting for an invalid key', () => {
    renderAt('/session/abc')
    expect(screen.getByText('Invalid session.')).toBeInTheDocument()
  })

  it('shows the lap counter above the tower once lap data arrives', () => {
    renderAt('/session/11334')
    expect(screen.queryByLabelText('Lap counter')).not.toBeInTheDocument()
    const ws = FakeWebSocket.last
    act(() => ws.open())
    act(() => ws.emit(snapshot({ lap: 7, total_laps: 44 })))
    expect(screen.getByLabelText('Lap counter')).toHaveTextContent('LAP 7 / 44')
  })

  it('draws the track map for the session, or says it is unavailable', async () => {
    stubTrack(200)
    renderAt('/session/11334')
    expect(await screen.findByRole('img', { name: 'Track layout' })).toBeInTheDocument()
    expect(vi.mocked(fetch).mock.calls[0][0]).toBe('/api/tracks/11334')
  })

  it('shows "Track map unavailable" when the circuit has no outline', async () => {
    renderAt('/session/11334')
    expect(await screen.findByText('Track map unavailable')).toBeInTheDocument()
  })
})
