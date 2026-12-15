import { Link } from 'react-router'

function LandingPage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-10 bg-neutral-950 px-4 text-neutral-100">
      <div className="text-center">
        <h1 className="text-4xl font-bold tracking-tight">Pitwall</h1>
        <p className="mt-2 text-neutral-400">Replay any Formula 1 session, lap by lap.</p>
      </div>
      <nav aria-label="Main" className="grid w-full max-w-sm gap-3">
        <Link
          to="/replays"
          className="rounded-lg border border-neutral-800 bg-neutral-900 px-6 py-5 text-center font-semibold transition hover:border-neutral-600 hover:bg-neutral-800"
        >
          Track replays
        </Link>
      </nav>
    </main>
  )
}

export default LandingPage
