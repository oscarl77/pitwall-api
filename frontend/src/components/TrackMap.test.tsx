import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { TrackOutline } from '../api/track.ts'
import { TrackMap } from './TrackMap.tsx'

const outline: TrackOutline = {
  circuit_key: 7,
  year: 2026,
  session_key: 11334,
  points: [
    [0, 0],
    [50, 0],
    [100, 0],
    [100, 100],
    [0, 100],
  ],
}

describe('TrackMap', () => {
  it('draws the circuit with a start/finish bar', () => {
    const { container } = render(<TrackMap outline={{ status: 'ready', data: outline }} />)
    expect(screen.getByRole('img', { name: 'Track layout' })).toBeInTheDocument()
    expect(container.querySelectorAll('path')).toHaveLength(2)
    expect(screen.getByTestId('start-line')).toBeInTheDocument()
  })

  it('says so while loading', () => {
    render(<TrackMap outline={{ status: 'loading' }} />)
    expect(screen.getByRole('status')).toHaveTextContent('Loading track…')
  })

  it('shows a message when there is no outline for the circuit', () => {
    render(<TrackMap outline={{ status: 'ready', data: null }} />)
    expect(screen.getByRole('status')).toHaveTextContent('Track map unavailable')
    expect(screen.queryByRole('img')).not.toBeInTheDocument()
  })

  it('shows the same message when the request failed', () => {
    render(<TrackMap outline={{ status: 'error', error: 'boom' }} />)
    expect(screen.getByRole('status')).toHaveTextContent('Track map unavailable')
  })
})
