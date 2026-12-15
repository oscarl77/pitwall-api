import { Link } from 'react-router'

function LandingPage() {
  return (
    <main className="relative flex min-h-screen flex-col items-center justify-center gap-12 overflow-hidden px-4">
      {/* Soft red glow behind the wordmark */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(50rem_26rem_at_50%_30%,rgba(225,6,0,0.14),transparent)]"
      />
      <div className="relative text-center">
        <span className="mx-auto mb-6 block h-1 w-12 rounded-full bg-accent" />
        <h1 className="text-5xl font-black tracking-[0.25em] sm:text-6xl">PITWALL</h1>
        <p className="mt-4 text-neutral-400">Replay any Formula 1 race, lap by lap.</p>
      </div>
      <nav aria-label="Main" className="relative w-full max-w-sm">
        <Link
          to="/replays"
          className="group flex items-center justify-between rounded-xl border border-neutral-800 bg-neutral-900/70 px-6 py-5 font-semibold backdrop-blur transition hover:border-accent/60 hover:bg-neutral-900"
        >
          Race replays
          <span
            aria-hidden="true"
            className="text-neutral-500 transition group-hover:translate-x-1 group-hover:text-accent"
          >
            →
          </span>
        </Link>
      </nav>
    </main>
  )
}

export default LandingPage
