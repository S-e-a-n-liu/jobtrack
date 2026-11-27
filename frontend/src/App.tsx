import { lazy, Suspense } from 'react'
import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth/context'
import Layout from './components/Layout'
import AiToolsPage from './pages/AiToolsPage'
import ApplicationPage from './pages/ApplicationPage'
import { LoginPage, RegisterPage } from './pages/AuthPages'
import BoardPage from './pages/BoardPage'
import SettingsPage from './pages/SettingsPage'

// The charts library is big, so the Stats page is loaded only when you open it.
const StatsPage = lazy(() => import('./pages/StatsPage'))

/** Only lets logged-in users through; everyone else goes to /login. */
function RequireAuth() {
  const { user, loading } = useAuth()
  if (loading) return <p className="center muted pad">Loading…</p>
  return user ? <Outlet /> : <Navigate to="/login" replace />
}

function GuestOnly() {
  const { user, loading } = useAuth()
  if (loading) return null
  return user ? <Navigate to="/" replace /> : <Outlet />
}

export default function App() {
  return (
    <Routes>
      <Route element={<GuestOnly />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
      </Route>
      <Route element={<RequireAuth />}>
        <Route element={<Layout />}>
          <Route path="/" element={<BoardPage />} />
          <Route path="/applications/:id" element={<ApplicationPage />} />
          <Route
            path="/stats"
            element={
              <Suspense fallback={<p className="muted">Loading…</p>}>
                <StatsPage />
              </Suspense>
            }
          />
          <Route path="/ai" element={<AiToolsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
