import type { ReactNode } from 'react'

/** Sticky, blurred top bar shared by the browsing pages. */
export function PageBar({ children }: { children: ReactNode }) {
  return (
    <header className="sticky top-0 z-10 flex items-center justify-between gap-4 border-b border-neutral-800/80 bg-neutral-950/80 px-6 py-3 backdrop-blur">
      {children}
    </header>
  )
}

export const barLinkClass =
  'text-sm text-neutral-400 transition hover:text-neutral-100'
