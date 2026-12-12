import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ReplayClockState } from '../replay/state/reducer.ts'
import { ReplayControls } from './ReplayControls.tsx'

const START = Date.parse('2026-07-19T13:00:00Z')
const END = START + 2 * 3600_000
const bounds = { startMs: START, endMs: END }

const clock = (over: Partial<ReplayClockState> = {}): ReplayClockState => ({
  sessionTimeMs: START + 60_000,
  isPaused: true,
  speed: 1,
  receivedAtMs: Date.now(),
  ...over,
})

function setup(props: Partial<React.ComponentProps<typeof ReplayControls>> = {}) {
  const handlers = { onPlay: vi.fn(), onPause: vi.fn(), onSetSpeed: vi.fn(), onSeek: vi.fn() }
  const base = { status: 'open' as const, clock: clock(), bounds, seekEpoch: 0, ...handlers }
  const utils = render(<ReplayControls {...base} {...props} />)
  const rerender = (next: Partial<React.ComponentProps<typeof ReplayControls>>) =>
    utils.rerender(<ReplayControls {...base} {...props} {...next} />)
  return { ...handlers, rerender }
}

beforeEach(() => vi.useFakeTimers({ now: 5_000_000, toFake: ['Date', 'setInterval', 'clearInterval'] }))
afterEach(() => vi.useRealTimers())

describe('play / pause', () => {
  it('shows Play when paused and sends play', () => {
    const { onPlay, onPause } = setup()
    fireEvent.click(screen.getByRole('button', { name: 'Play' }))
    expect(onPlay).toHaveBeenCalledOnce()
    expect(onPause).not.toHaveBeenCalled()
  })

  it('shows Pause when playing and sends pause', () => {
    const { onPlay, onPause } = setup({ clock: clock({ isPaused: false }) })
    fireEvent.click(screen.getByRole('button', { name: 'Pause' }))
    expect(onPause).toHaveBeenCalledOnce()
    expect(onPlay).not.toHaveBeenCalled()
  })

  it('disables everything until connected', () => {
    setup({ status: 'connecting', clock: null })
    expect(screen.getByRole('button', { name: 'Play' })).toBeDisabled()
    expect(screen.getByRole('combobox', { name: 'Playback speed' })).toBeDisabled()
    expect(screen.getByRole('slider', { name: 'Seek' })).toBeDisabled()
  })
})

describe('icons', () => {
  it('renders the play and pause buttons as icons with accessible names', () => {
    const { rerender } = setup()
    const play = screen.getByRole('button', { name: 'Play' })
    expect(play.querySelector('svg')).not.toBeNull()
    expect(play).toHaveTextContent('')
    rerender({ clock: clock({ isPaused: false }) })
    const pause = screen.getByRole('button', { name: 'Pause' })
    expect(pause.querySelector('svg')).not.toBeNull()
    expect(pause).toHaveTextContent('')
  })
})

describe('speed', () => {
  it('reflects the server speed and sends changes as numbers', () => {
    const { onSetSpeed } = setup({ clock: clock({ speed: 4 }) })
    const select = screen.getByRole('combobox', { name: 'Playback speed' })
    expect(select).toHaveValue('4')
    fireEvent.change(select, { target: { value: '60' } })
    expect(onSetSpeed).toHaveBeenCalledWith(60)
  })

  it('includes an unlisted server speed as an option', () => {
    setup({ clock: clock({ speed: 3 }) })
    expect(screen.getByRole('option', { name: '3×' })).toBeInTheDocument()
  })
})

describe('seek scrubber', () => {
  it('is bounded by session start/end and shows elapsed time', () => {
    setup()
    const slider = screen.getByRole('slider', { name: 'Seek' })
    expect(slider).toHaveAttribute('min', String(START))
    expect(slider).toHaveAttribute('max', String(END))
    expect(slider).toHaveValue(String(START + 60_000))
    expect(screen.getByLabelText('Elapsed time')).toHaveTextContent('0:01:00 / 2:00:00')
  })

  it('is disabled when session_end is unknown', () => {
    setup({ bounds: { startMs: START, endMs: null } })
    expect(screen.getByRole('slider', { name: 'Seek' })).toBeDisabled()
  })

  it('sends one seek on release, not while dragging', () => {
    const { onSeek } = setup()
    const slider = screen.getByRole('slider', { name: 'Seek' })
    fireEvent.change(slider, { target: { value: String(START + 600_000) } })
    fireEvent.change(slider, { target: { value: String(START + 900_000) } })
    expect(onSeek).not.toHaveBeenCalled()
    expect(screen.getByLabelText('Elapsed time')).toHaveTextContent('0:15:00')
    fireEvent.pointerUp(slider)
    expect(onSeek).toHaveBeenCalledOnce()
    expect(onSeek.mock.calls[0][0]).toEqual(new Date(START + 900_000))
  })

  it('clamps the seek target to the session bounds', () => {
    const { onSeek } = setup()
    const slider = screen.getByRole('slider', { name: 'Seek' })
    fireEvent.change(slider, { target: { value: String(END + 999_000) } })
    fireEvent.pointerUp(slider)
    expect(onSeek.mock.calls[0][0]).toEqual(new Date(END))
  })

  it('does not send a seek on release without a drag', () => {
    const { onSeek } = setup()
    fireEvent.pointerUp(screen.getByRole('slider', { name: 'Seek' }))
    expect(onSeek).not.toHaveBeenCalled()
  })

  it('holds the target after release until the server confirms with a higher epoch', () => {
    const { rerender } = setup({ seekEpoch: 3 })
    const slider = screen.getByRole('slider', { name: 'Seek' })
    fireEvent.change(slider, { target: { value: String(START + 900_000) } })
    fireEvent.pointerUp(slider)
    // Old clock still arrives (e.g. a tick): thumb must not snap back.
    rerender({ seekEpoch: 3, clock: clock({ sessionTimeMs: START + 70_000 }) })
    expect(slider).toHaveValue(String(START + 900_000))
    // Server confirms the seek.
    rerender({ seekEpoch: 4, clock: clock({ sessionTimeMs: START + 900_000 }) })
    expect(slider).toHaveValue(String(START + 900_000))
    rerender({ seekEpoch: 4, clock: clock({ sessionTimeMs: START + 905_000 }) })
    expect(slider).toHaveValue(String(START + 905_000))
  })

  it('follows the interpolated clock while playing', () => {
    setup({ clock: clock({ isPaused: false, speed: 2, receivedAtMs: Date.now() }) })
    act(() => void vi.advanceTimersByTime(10_000))
    expect(screen.getByRole('slider', { name: 'Seek' })).toHaveValue(String(START + 60_000 + 20_000))
  })
})
