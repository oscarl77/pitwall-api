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
      className="border-b border-neutral-800 bg-neutral-900 px-3 py-2.5 text-base font-bold tabular-nums"
    >
      <span className="text-xs font-semibold tracking-widest text-accent">LAP </span>
      {lap ?? '–'}
      <span className="font-normal text-neutral-500"> / {totalLaps}</span>
    </p>
  )
}
