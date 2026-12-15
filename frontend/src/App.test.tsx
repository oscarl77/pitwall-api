import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Meeting } from './api/meetings.ts'
import App from './App.tsx'
import { FakeWebSocket } from './test/FakeWebSocket.ts'

const meeting = (key: number, circuit: string, sessions: [number, string][]): Meeting => ({
  meeting_key: key,
  circuit_short_name: circuit,
  country_name: 'Belgium',
  date_start: '2025-07-27T13:00:00Z',
  sessions: sessions.map(([session_key, session_name]) => ({
    session_key,
    session_name,
    session_type: session_name === 'Qualifying' ? 'Qualifying' : 'Race',
    date_start: null,
  })),
})

const MEETINGS: Record<string, Meeting[]> = {
  '2025': [meeting(1, 'Spa-Francorchamps', [[501, 'Qualifying'], [502, 'Race']]), meeting(2, 'Monza', [[601, 'Race']])],
  '2024': [meeting(3, 'Silverstone', [[701, 'Race']])],
}

function mockApi() {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: string) => {
      const url = new URL(input, 'http://localhost')
      if (url.pathname.startsWith('/api/tracks/')) return new Response(null, { status: 404 })
      const body = url.pathname.endsWith('/meetings/years')
        ? [2025, 2024]
        : (MEETINGS[url.searchParams.get('year') ?? ''] ?? [])
      return new Response(JSON.stringify(body), { status: 200 })
    }),
  )
}

const renderApp = (path = '/') =>
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )

beforeEach(() => {
  FakeWebSocket.reset()
  vi.stubGlobal('WebSocket', FakeWebSocket)
  mockApi()
})
afterEach(() => vi.unstubAllGlobals())

describe('session picker flow', () => {
  it('goes landing → year → track → session → replay', async () => {
    const user = userEvent.setup()
    renderApp()

    await user.click(screen.getByRole('link', { name: 'Race replays' }))

    // Newest year is selected by default and its tracks are shown as a grid of links.
    expect(await screen.findByRole('link', { name: /Spa-Francorchamps/ })).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Year' })).toHaveValue('2025')
    expect(screen.getByRole('link', { name: /Monza/ })).toBeInTheDocument()

    // Switching year swaps the tracks.
    await user.selectOptions(screen.getByRole('combobox', { name: 'Year' }), '2024')
    expect(await screen.findByRole('link', { name: /Silverstone/ })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /Monza/ })).not.toBeInTheDocument()

    await user.selectOptions(screen.getByRole('combobox', { name: 'Year' }), '2025')
    await user.click(await screen.findByRole('link', { name: /Spa-Francorchamps/ }))

    // Qualifying is hidden; only the race is offered, then the socket opens for that key.
    expect(await screen.findByRole('link', { name: 'Race' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Qualifying' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('link', { name: 'Race' }))
    expect(FakeWebSocket.last.url).toContain('/replay/ws/502')
  })

  it('shows a message when the track is unknown', async () => {
    renderApp('/replays/2025/999')
    expect(await screen.findByText('Track not found.')).toBeInTheDocument()
  })

  it('shows an error when the API fails', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('boom', { status: 500 })))
    renderApp('/replays')
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Request failed (500)'))
  })
})
