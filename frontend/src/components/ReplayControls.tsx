import { useState } from 'react'
import { SPEEDS } from '../replay/format/speeds.ts'
import { formatElapsed } from '../replay/format/formatElapsed.ts'
import type { ConnectionStatus, ReplayClockState } from '../replay/state/reducer.ts'
import { useInterpolatedTime } from '../replay/state/useInterpolatedTime.ts'


interface ReplayControlsProps {
  status: ConnectionStatus
  clock: ReplayClockState | null
  bounds: { startMs: number | null; endMs: number | null }
  /** Incremented by the server for every applied seek; confirms a pending seek. */
  seekEpoch: number
  onPlay: () => void
  onPause: () => void
  onSetSpeed: (speed: number) => void
  onSeek: (target: Date) => void
}

function PlayIcon() {
  return (
    <svg viewBox="0 0 24 24" className="size-5 fill-current" aria-hidden="true">
      <path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.5-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5Z" />
    </svg>
  )
}

function PauseIcon() {
  return (
    <svg viewBox="0 0 24 24" className="size-5 fill-current" aria-hidden="true">
      <rect x="6" y="5" width="4" height="14" rx="1" />
      <rect x="14" y="5" width="4" height="14" rx="1" />
    </svg>
  )
}

export function ReplayControls({
  status,
  clock,
  bounds,
  seekEpoch,
  onPlay,
  onPause,
  onSetSpeed,
  onSeek,
}: ReplayControlsProps) {
  const { startMs, endMs } = bounds
  const live = useInterpolatedTime(clock, startMs, endMs)
  // dragMs: value while the thumb is held. pending: target we sent, shown until the
  // server confirms with a higher seek_epoch (so the thumb doesn't snap back meanwhile).
  const [dragMs, setDragMs] = useState<number | null>(null)
  const [pending, setPending] = useState<{ target: number; epoch: number } | null>(null)

  const playing = clock?.isPaused === false
  const connected = status === 'open' && clock !== null
  const canScrub = connected && startMs !== null && endMs !== null && endMs > startMs
  const pendingActive = pending !== null && seekEpoch <= pending.epoch
  const shown = dragMs ?? (pendingActive ? pending.target : live)

  const speeds = clock && !SPEEDS.includes(clock.speed) ? [...SPEEDS, clock.speed].sort((a, b) => a - b) : SPEEDS

  const commit = () => {
    if (dragMs === null || startMs === null || endMs === null) return
    const target = Math.min(Math.max(dragMs, startMs), endMs)
    setPending({ target, epoch: seekEpoch })
    setDragMs(null)
    onSeek(new Date(target))
  }

  const progress =
    shown !== null && startMs !== null && endMs !== null && endMs > startMs
      ? Math.min(100, Math.max(0, ((shown - startMs) / (endMs - startMs)) * 100))
      : 0

  const elapsed = shown !== null && startMs !== null ? formatElapsed(shown - startMs) : '–:––:––'
  const total = startMs !== null && endMs !== null ? formatElapsed(endMs - startMs) : '–:––:––'

  return (
    <div className="flex h-full items-center gap-4 text-sm">
      <button
        type="button"
        disabled={!connected}
        onClick={playing ? onPause : onPlay}
        aria-label={playing ? 'Pause' : 'Play'}
        title={playing ? 'Pause' : 'Play'}
        className="flex size-10 items-center justify-center rounded-full bg-accent text-white shadow-lg shadow-accent/20 transition hover:bg-red-500 disabled:bg-neutral-800 disabled:text-neutral-500 disabled:shadow-none"
      >
        {playing ? <PauseIcon /> : <PlayIcon />}
      </button>

      <label className="flex items-center gap-2 text-neutral-400">
        Speed
        <select
          aria-label="Playback speed"
          disabled={!connected}
          value={clock?.speed ?? 1}
          onChange={(e) => onSetSpeed(Number(e.target.value))}
          className="cursor-pointer rounded-lg border border-neutral-700 bg-neutral-900 px-2 py-1 text-neutral-100 transition hover:border-neutral-500 disabled:opacity-40"
        >
          {speeds.map((s) => (
            <option key={s} value={s}>
              {s}×
            </option>
          ))}
        </select>
      </label>

      <span className="w-32 text-right font-mono text-xs tabular-nums text-neutral-400" aria-label="Elapsed time">
        {elapsed} / {total}
      </span>

      <input
        type="range"
        aria-label="Seek"
        className="seek min-w-0 flex-1"
        style={{ '--progress': `${progress}%` } as React.CSSProperties}
        disabled={!canScrub}
        min={startMs ?? 0}
        max={endMs ?? 0}
        step={1000}
        value={shown ?? startMs ?? 0}
        onChange={(e) => setDragMs(Number(e.target.value))}
        onPointerUp={commit}
        onKeyUp={commit}
        onBlur={commit}
      />
    </div>
  )
}
