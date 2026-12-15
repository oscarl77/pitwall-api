/** Dev: '/api' is proxied to FastAPI by Vite. Prod: set VITE_API_URL at build time. */
export const API_BASE: string = import.meta.env.VITE_API_URL ?? '/api'

export class HttpError extends Error {
  status: number

  constructor(status: number) {
    super(`Request failed (${status})`)
    this.status = status
  }
}

export async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { signal })
  if (!res.ok) throw new HttpError(res.status)
  return (await res.json()) as T
}
