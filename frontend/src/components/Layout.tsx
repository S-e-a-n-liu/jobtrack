import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/context'
import { useReminders } from '../api/hooks'

export default function Layout() {
  const { user, logout } = useAuth()
  const reminders = useReminders()
  const due = reminders.data?.length ?? 0

  return (
    <div className="shell">
      <header className="topbar">
        <NavLink to="/" className="brand">
          <span className="brand-mark">◆</span> JobTrack
        </NavLink>
        <nav className="nav">
          <NavLink to="/" end>
            Board
            {due > 0 && (
              <span className="pill pill-warn" title={`${due} follow-up(s) due`}>
                {due}
              </span>
            )}
          </NavLink>
          <NavLink to="/stats">Stats</NavLink>
          <NavLink to="/ai">AI Tools</NavLink>
          <NavLink to="/settings">Settings</NavLink>
        </nav>
        <div className="topbar-right">
          <span className="muted small">{user?.full_name || user?.email}</span>
          <button className="btn btn-ghost btn-sm" onClick={logout}>
            Log out
          </button>
        </div>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}
