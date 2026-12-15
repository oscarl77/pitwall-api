import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { LapCounter } from './LapCounter.tsx'

describe('LapCounter', () => {
  it('shows the current lap and the race distance', () => {
    render(<LapCounter lap={23} totalLaps={44} />)
    expect(screen.getByLabelText('Lap counter')).toHaveTextContent('LAP 23 / 44')
  })

  it('shows a dash before lap 1 has started', () => {
    render(<LapCounter lap={null} totalLaps={44} />)
    expect(screen.getByLabelText('Lap counter')).toHaveTextContent('LAP – / 44')
  })

  it('renders nothing when the session has no lap data', () => {
    const { container } = render(<LapCounter lap={null} totalLaps={null} />)
    expect(container).toBeEmptyDOMElement()
  })
})
