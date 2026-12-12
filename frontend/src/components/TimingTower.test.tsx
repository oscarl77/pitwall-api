import { act, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { row } from '../test/fixtures.ts'
import { HIGHLIGHT_MS, ROW_HEIGHT_PX, TimingTower } from './TimingTower.tsx'

const rows = [
  row(1, 12, { acronym: 'ANT', team_name: 'Mercedes', team_colour: '00D7B6' }),
  row(2, 3, { acronym: 'VER', team_name: 'Red Bull Racing', team_colour: '4781D7' }),
]

describe('TimingTower', () => {
  it('renders one row per driver in order with acronym, team and position', () => {
    render(<TimingTower rows={rows} status="open" />)
    const items = within(screen.getByRole('list', { name: 'Timing tower' })).getAllByRole('listitem')
    expect(items).toHaveLength(2)
    expect(items[0]).toHaveTextContent('1')
    expect(items[0]).toHaveTextContent('ANT')
    expect(items[0]).toHaveTextContent('Mercedes')
    expect(items[1]).toHaveTextContent('VER')
  })

  it('paints the team colour bar, normalised to #RRGGBB', () => {
    render(<TimingTower rows={rows} status="open" />)
    const bar = within(screen.getByTestId('row-12')).getByTestId('team-colour')
    expect(bar).toHaveStyle({ backgroundColor: 'rgb(0, 215, 182)' })
  })

  it('uses a neutral colour when team_colour is null', () => {
    render(<TimingTower rows={[row(1, 5, { team_colour: null })]} status="open" />)
    expect(within(screen.getByTestId('row-5')).getByTestId('team-colour')).toHaveStyle({
      backgroundColor: 'rgb(107, 114, 128)',
    })
  })

  it('falls back to #number when acronym is missing and shows – for null position', () => {
    render(<TimingTower rows={[row(null, 44, { acronym: null })]} status="open" />)
    const li = screen.getByTestId('row-44')
    expect(li).toHaveTextContent('#44')
    expect(li).toHaveTextContent('–')
  })

  it('moves a row by transform when positions change, keeping the same element', () => {
    const { rerender } = render(<TimingTower rows={rows} status="open" />)
    const ver = screen.getByTestId('row-3')
    expect(ver.style.transform).toBe(`translateY(${ROW_HEIGHT_PX}px)`)
    rerender(<TimingTower rows={[rows[1], rows[0]]} status="open" />)
    expect(screen.getByTestId('row-3')).toBe(ver)
    expect(ver.style.transform).toBe('translateY(0px)')
    expect(screen.getByTestId('row-12').style.transform).toBe(`translateY(${ROW_HEIGHT_PX}px)`)
  })

  it('shows connecting, waiting, closed and error states', () => {
    const { rerender } = render(<TimingTower rows={[]} status="connecting" />)
    expect(screen.getByRole('status')).toHaveTextContent('Connecting')
    rerender(<TimingTower rows={[]} status="open" />)
    expect(screen.getByRole('status')).toHaveTextContent('Waiting for positions')
    rerender(<TimingTower rows={[]} status="closed" />)
    expect(screen.getByRole('status')).toHaveTextContent('Connection closed')
    rerender(
      <TimingTower
        rows={[]}
        status="error"
        error={{ code: 'SESSION_NOT_FOUND', message: 'No position_events found' }}
      />,
    )
    expect(screen.getByRole('status')).toHaveTextContent('No position_events found')
  })

  it('keeps showing the last rows if the connection closes', () => {
    render(<TimingTower rows={rows} status="closed" />)
    expect(screen.getByRole('list', { name: 'Timing tower' })).toBeInTheDocument()
  })
})

describe('TimingTower motion', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  const swapped = [rows[1], rows[0]]

  it('uses a shorter slide at higher replay speeds', () => {
    const { rerender } = render(<TimingTower rows={rows} status="open" speed={1} />)
    expect(screen.getByTestId('row-12').style.transitionDuration).toBe('700ms')
    rerender(<TimingTower rows={rows} status="open" speed={10} />)
    expect(screen.getByTestId('row-12').style.transitionDuration).toBe('500ms')
    rerender(<TimingTower rows={rows} status="open" speed={60} />)
    expect(screen.getByTestId('row-12').style.transitionDuration).toBe('300ms')
  })

  it('highlights a driver that gained a place and one that lost a place', () => {
    const { rerender } = render(<TimingTower rows={rows} status="open" />)
    expect(screen.queryByRole('img', { name: /place/ })).toBeNull()
    rerender(<TimingTower rows={swapped} status="open" />)
    const up = within(screen.getByTestId('row-3')).getByRole('img', { name: 'Gained a place' })
    const down = within(screen.getByTestId('row-12')).getByRole('img', { name: 'Lost a place' })
    expect(up).toHaveClass('stroke-green-500')
    expect(down).toHaveClass('stroke-red-500')
  })

  it('clears the highlight after it has played', () => {
    const { rerender } = render(<TimingTower rows={rows} status="open" />)
    rerender(<TimingTower rows={swapped} status="open" />)
    act(() => void vi.advanceTimersByTime(HIGHLIGHT_MS + 10))
    expect(screen.queryByRole('img', { name: /place/ })).toBeNull()
  })

  it('does not highlight unchanged drivers or the first render', () => {
    const three = [...rows, row(3, 81)]
    const { rerender } = render(<TimingTower rows={rows} status="open" />)
    rerender(<TimingTower rows={three} status="open" />)
    expect(screen.queryByRole('img', { name: /place/ })).toBeNull()
  })

  it('snaps without sliding or highlighting when a seek changes the order', () => {
    const { rerender } = render(<TimingTower rows={rows} status="open" seekEpoch={0} />)
    rerender(<TimingTower rows={swapped} status="open" seekEpoch={1} />)
    const ver = screen.getByTestId('row-3')
    expect(ver.style.transitionDuration).toBe('0ms')
    expect(ver.style.transform).toBe('translateY(0px)')
    expect(screen.queryByRole('img', { name: /place/ })).toBeNull()
  })

  it('slides again for ordinary updates after a seek', () => {
    const { rerender } = render(<TimingTower rows={rows} status="open" seekEpoch={0} />)
    rerender(<TimingTower rows={swapped} status="open" seekEpoch={1} />)
    rerender(<TimingTower rows={rows} status="open" seekEpoch={1} />)
    expect(screen.getByTestId('row-3').style.transitionDuration).toBe('700ms')
    expect(within(screen.getByTestId('row-3')).getByRole('img', { name: 'Lost a place' })).toBeInTheDocument()
  })
})
