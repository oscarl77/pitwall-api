import { Navigate, Route, Routes } from 'react-router'
import LandingPage from './pages/LandingPage.tsx'
import MeetingPage from './pages/MeetingPage.tsx'
import ReplayPage from './pages/ReplayPage.tsx'
import ReplaysPage from './pages/ReplaysPage.tsx'

// Frontend routes deliberately avoid `/replay` (WebSocket proxy) and `/api` (REST proxy).
function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/replays" element={<ReplaysPage />} />
      <Route path="/replays/:year/:meetingKey" element={<MeetingPage />} />
      <Route path="/session/:sessionKey" element={<ReplayPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
