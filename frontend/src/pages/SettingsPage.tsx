import { useState, type FormEvent } from 'react'
import { api } from '../api/client'
import { useChangePassword, useUpdateMe } from '../api/hooks'
import { useAuth } from '../auth/context'

export default function SettingsPage() {
  const { user, logout } = useAuth()
  const updateMe = useUpdateMe() // profile form
  const toggle = useUpdateMe() // reminders checkbox (separate, so 'Saved ✓' only shows for the form)
  const changePw = useChangePassword()
  const [name, setName] = useState(user?.full_name ?? '')
  const [pw, setPw] = useState({ current_password: '', new_password: '' })
  const [pwDone, setPwDone] = useState(false)

  if (!user) return null

  async function savePassword(e: FormEvent) {
    e.preventDefault()
    setPwDone(false)
    await changePw.mutateAsync(pw)
    setPw({ current_password: '', new_password: '' })
    setPwDone(true)
  }

  async function deleteAccount() {
    if (!confirm('Delete your account and ALL applications? This cannot be undone.')) return
    await api('/users/me', { method: 'DELETE' })
    logout()
  }

  return (
    <div className="settings">
      <div className="page-header">
        <h1>Settings</h1>
      </div>

      <section className="card">
        <h3>Profile</h3>
        <form
          className="form"
          onSubmit={(e) => {
            e.preventDefault()
            updateMe.mutate({ full_name: name })
          }}
        >
          <label>
            Email
            <input value={user.email} disabled />
          </label>
          <label>
            Name
            <input value={name} onChange={(e) => setName(e.target.value)} />
          </label>
          <div className="form-actions">
            <button className="btn btn-primary btn-sm" disabled={updateMe.isPending}>
              Save
            </button>
            {updateMe.isSuccess && <span className="muted small">Saved ✓</span>}
          </div>
        </form>
      </section>

      <section className="card">
        <h3>Reminders</h3>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={user.email_reminders}
            onChange={(e) => toggle.mutate({ email_reminders: e.target.checked })}
          />
          Email me when follow-ups are due
        </label>
        <p className="muted small">Due follow-ups always show on your board, whatever this setting is.</p>
      </section>

      <section className="card">
        <h3>Change password</h3>
        <form className="form" onSubmit={savePassword}>
          <input
            type="password"
            placeholder="Current password"
            autoComplete="current-password"
            required
            value={pw.current_password}
            onChange={(e) => setPw({ ...pw, current_password: e.target.value })}
          />
          <input
            type="password"
            placeholder="New password (8+ characters)"
            autoComplete="new-password"
            minLength={8}
            required
            value={pw.new_password}
            onChange={(e) => setPw({ ...pw, new_password: e.target.value })}
          />
          {changePw.error && <p className="error small">{changePw.error.message}</p>}
          <div className="form-actions">
            <button className="btn btn-primary btn-sm" disabled={changePw.isPending}>
              Update password
            </button>
            {pwDone && <span className="muted small">Password updated ✓</span>}
          </div>
        </form>
      </section>

      <section className="card danger-zone">
        <h3>Danger zone</h3>
        <button className="btn btn-danger" onClick={deleteAccount}>
          Delete account
        </button>
      </section>
    </div>
  )
}
