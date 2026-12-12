import { act, renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'
import { FakeWebSocket } from '../../test/FakeWebSocket.ts'
import { row, snapshot } from '../../test/fixtures.ts'
import { useReplaySocket } from './useReplaySocket.ts'

const createSocket = (url: string) => new FakeWebSocket(url)
const setup = (key = 11334) =>
  renderHook(({ k }) => useReplaySocket(k, { createSocket }), {
    initialProps: { k: key },
  })

beforeEach(() => FakeWebSocket.reset())

describe('useReplaySocket', () => {
  it('connects to /replay/ws/{key} on the page host and reports status', () => {
    const { result } = setup()
    expect(FakeWebSocket.last.url).toMatch(/^wss?:\/\/.+\/replay\/ws\/11334$/)
    expect(result.current.state.status).toBe('connecting')
    act(() => FakeWebSocket.last.open())
    expect(result.current.state.status).toBe('open')
    act(() => FakeWebSocket.last.serverClose())
    expect(result.current.state.status).toBe('closed')
  })

  it('feeds snapshots through the reducer and ignores garbage frames', () => {
    const { result } = setup()
    const ws = FakeWebSocket.last
    act(() => ws.open())
    act(() => ws.emit(snapshot({ tower: [row(1, 4), row(2, 81)] })))
    act(() => ws.emit('not json'))
    act(() => ws.emit({ type: 'mystery' }))
    expect(result.current.state.tower.map((r) => r.driver_number)).toEqual([4, 81])
    expect(result.current.state.lastSeq).toBe(1)
  })

  it('surfaces SESSION_NOT_FOUND as an error', () => {
    const { result } = setup(1)
    const ws = FakeWebSocket.last
    act(() => ws.open())
    act(() => ws.emit({ type: 'error', code: 'SESSION_NOT_FOUND', message: 'x' }))
    act(() => ws.serverClose())
    expect(result.current.state.status).toBe('error')
    expect(result.current.state.error?.code).toBe('SESSION_NOT_FOUND')
  })

  it('sends commands as the exact wire JSON', () => {
    const { result } = setup()
    const ws = FakeWebSocket.last
    act(() => ws.open())
    act(() => {
      result.current.play()
      result.current.pause()
      result.current.setSpeed(4)
      result.current.seek(new Date('2025-03-16T04:00:00Z'))
    })
    expect(ws.sent).toEqual([
      { type: 'play', cmd_id: 'c-1' },
      { type: 'pause', cmd_id: 'c-2' },
      { type: 'set_speed', speed: 4, cmd_id: 'c-3' },
      {
        type: 'seek',
        target_time: '2025-03-16T04:00:00.000Z',
        client_seek_id: 4,
        cmd_id: 'c-5',
      },
    ])
  })

  it('does not send commands before the socket is open or after it closes', () => {
    const { result } = setup()
    const ws = FakeWebSocket.last
    act(() => result.current.play())
    expect(ws.sent).toEqual([])
    act(() => ws.open())
    act(() => ws.serverClose())
    act(() => result.current.play())
    expect(ws.sent).toEqual([])
  })

  it('closes the socket on unmount', () => {
    const { unmount } = setup()
    const ws = FakeWebSocket.last
    unmount()
    expect(ws.closed).toBe(true)
  })

  it('on session change closes the old socket, resets state, and ignores the old socket', () => {
    const { result, rerender } = setup(11334)
    const first = FakeWebSocket.last
    act(() => first.open())
    act(() => first.emit(snapshot({ seq: 7, tower: [row(1, 4)] })))
    rerender({ k: 9999 })
    const second = FakeWebSocket.last
    expect(second).not.toBe(first)
    expect(first.closed).toBe(true)
    expect(second.url).toMatch(/\/replay\/ws\/9999$/)
    expect(result.current.state.tower).toEqual([])
    expect(result.current.state.lastSeq).toBe(0)

    act(() => first.emit(snapshot({ seq: 8, tower: [row(1, 99)] })))
    expect(result.current.state.tower).toEqual([])
    act(() => second.open())
    act(() => second.emit(snapshot({ seq: 1, session_key: 9999, tower: [row(1, 81)] })))
    expect(result.current.state.tower.map((r) => r.driver_number)).toEqual([81])
  })
})
