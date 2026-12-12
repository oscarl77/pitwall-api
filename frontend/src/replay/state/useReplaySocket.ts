import { useCallback, useEffect, useReducer, useRef } from 'react'
import { parseServerMessage } from '../protocol/parse.ts'
import { initialState, replayReducer } from './reducer.ts'
import type { ReplayState } from './reducer.ts'
import type { ClientCommand } from '../protocol/types.ts'

/** The subset of WebSocket the hook uses; lets tests inject a fake. */
export interface SocketLike {
  readyState: number
  send(data: string): void
  close(): void
  onopen: ((ev: unknown) => void) | null
  onmessage: ((ev: { data: unknown }) => void) | null
  onclose: ((ev: unknown) => void) | null
  onerror: ((ev: unknown) => void) | null
}

const OPEN = 1

export interface UseReplaySocketOptions {
  url?: string
  createSocket?: (url: string) => SocketLike
}

export function defaultReplayUrl(sessionKey: number): string {
  const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws'
  return `${scheme}://${window.location.host}/replay/ws/${sessionKey}`
}

export interface ReplayApi {
  state: ReplayState
  play: () => void
  pause: () => void
  setSpeed: (speed: number) => void
  seek: (target: Date) => void
}

export function useReplaySocket(
  sessionKey: number,
  options: UseReplaySocketOptions = {},
): ReplayApi {
  const { url, createSocket } = options
  const [state, dispatch] = useReducer(replayReducer, initialState)
  const socketRef = useRef<SocketLike | null>(null)
  const counterRef = useRef(0)

  useEffect(() => {
    let active = true
    dispatch({ type: 'connecting' })
    const target = url ?? defaultReplayUrl(sessionKey)
    const ws = createSocket
      ? createSocket(target)
      : (new WebSocket(target) as unknown as SocketLike)
    socketRef.current = ws

    ws.onopen = () => {
      if (active) dispatch({ type: 'open' })
    }
    ws.onmessage = (ev) => {
      if (!active) return
      const message = parseServerMessage(ev.data)
      if (message) dispatch({ type: 'message', message, receivedAtMs: Date.now() })
    }
    ws.onerror = () => {
      if (active) dispatch({ type: 'socket_error' })
    }
    ws.onclose = () => {
      if (active) dispatch({ type: 'closed' })
    }

    return () => {
      active = false
      if (socketRef.current === ws) socketRef.current = null
      ws.close()
    }
  }, [sessionKey, url, createSocket])

  const send = useCallback((cmd: ClientCommand) => {
    const ws = socketRef.current
    if (!ws || ws.readyState !== OPEN) return
    ws.send(JSON.stringify(cmd))
  }, [])

  const nextId = () => `c-${++counterRef.current}`

  const play = useCallback(() => send({ type: 'play', cmd_id: nextId() }), [send])
  const pause = useCallback(
    () => send({ type: 'pause', cmd_id: nextId() }),
    [send],
  )
  const setSpeed = useCallback(
    (speed: number) => send({ type: 'set_speed', speed, cmd_id: nextId() }),
    [send],
  )
  const seek = useCallback(
    (target: Date) =>
      send({
        type: 'seek',
        target_time: target.toISOString(),
        client_seek_id: ++counterRef.current,
        cmd_id: nextId(),
      }),
    [send],
  )

  return { state, play, pause, setSpeed, seek }
}
