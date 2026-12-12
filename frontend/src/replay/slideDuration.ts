/** Row slide time in ms. Shorter at high replay speeds so back-to-back updates don't cut each other off. */
export function slideDurationMs(speed: number): number {
  if (speed <= 1) return 700
  if (speed <= 10) return 500
  return 300
}
