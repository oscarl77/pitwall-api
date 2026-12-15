interface LapCounterProps {
  lap: number | null
  totalLaps: number | null
}

/** "LAP 23 / 44" above the timing tower. Hidden when the session has no lap data. */
export function LapCounter({ lap, totalLaps }: LapCounterProps) {
  if (totalLaps === null) return null
  return (
    <p
      aria-label="Lap counter"
      className="px-3 pb-2 text-sm font-semibold tracking-wide tabular-nums"
    >
      <span className="text-neutral-400">LAP </span>
      {lap ?? '–'}
      <span className="text-neutral-400"> / {totalLaps}</span>
    </p>
  )
}
