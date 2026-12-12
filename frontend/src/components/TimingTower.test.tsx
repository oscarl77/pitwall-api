import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { row } from '../test/fixtures.ts'
import { ROW_HEIGHT_PX, TimingTower } from './TimingTower.tsx'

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
