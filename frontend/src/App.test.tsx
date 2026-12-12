import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App.tsx'
import { FakeWebSocket } from './test/FakeWebSocket.ts'
import { row, snapshot, START } from './test/fixtures.ts'

beforeEach(() => {
  FakeWebSocket.reset()
  vi.stubGlobal('WebSocket', FakeWebSocket)
})
afterEach(() => vi.unstubAllGlobals())

describe('App', () => {
  it('seeks once to session_start after init, then renders the tower', () => {
    render(<App />)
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
    render(<App />)
    expect(screen.getByRole('banner')).toHaveTextContent('Session 11334')
    const ws = FakeWebSocket.last
    act(() => ws.open())
    act(() => ws.emit(snapshot()))
    expect(screen.getByRole('banner')).toHaveTextContent('Race · Spa-Francorchamps · 2026')
  })

  it('wires the bottom controls to the socket', () => {
    render(<App />)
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
})
