import { render } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { CountryFlag } from './CountryFlag.tsx'

describe('CountryFlag', () => {
  it('renders an svg for a known country', () => {
    const { container } = render(<CountryFlag country="Belgium" />)
    expect(container.querySelector('svg')).toBeInTheDocument()
  })

  it('renders nothing for unknown or missing countries', () => {
    const unknown = render(<CountryFlag country="Atlantis" />)
    expect(unknown.container).toBeEmptyDOMElement()
    const missing = render(<CountryFlag country={null} />)
    expect(missing.container).toBeEmptyDOMElement()
  })
})
