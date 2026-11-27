import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  useAddContact,
  useAddNote,
  useApplication,
  useDeleteApplication,
  useDeleteContact,
  useDeleteNote,
  useMatch,
  useUpdateApplication,
} from '../api/hooks'
import ApplicationForm from '../components/ApplicationForm'
import type { FormValues } from '../components/formValues'
import MatchResultView from '../components/MatchResultView'
import StatusBadge from '../components/StatusBadge'
import { STATUS_LABEL, formatDate, formatDateTime, formatSalary } from '../lib/format'
import { STATUSES, type Application, type Status } from '../types'

export default function ApplicationPage() {
  const id = Number(useParams().id)
  const { data: app, isLoading, error } = useApplication(id)

  if (isLoading) return <p className="muted">Loading…</p>
  if (error || !app)
    return (
      <div className="card">
        <p className="error">{error?.message ?? 'Not found'}</p>
        <Link to="/">← Back to board</Link>
      </div>
    )
  return <ApplicationDetail app={app} />
}

function toForm(a: Application): FormValues {
  return {
    company: a.company,
    role: a.role,
    location: a.location,
    url: a.url,
    salary_min: a.salary_min?.toString() ?? '',
    salary_max: a.salary_max?.toString() ?? '',
    status: a.status,
    applied_date: a.applied_date ?? '',
    follow_up_date: a.follow_up_date ?? '',
    job_description: a.job_description,
  }
}

function ApplicationDetail({ app }: { app: Application }) {
  const nav = useNavigate()
  const update = useUpdateApplication(app.id)
  const del = useDeleteApplication()
  const [editing, setEditing] = useState(false)
  const salary = formatSalary(app.salary_min, app.salary_max)

  async function remove() {
    if (!confirm(`Delete ${app.role} at ${app.company}? This can't be undone.`)) return
    await del.mutateAsync(app.id)
    nav('/')
  }

  return (
    <div className="detail">
      <Link to="/" className="muted small">
        ← Back to board
      </Link>
      <div className="page-header">
        <div>
          <h1>{app.role}</h1>
          <p className="subtitle">
            {app.company}
            {app.location && <> · {app.location}</>}
            {salary && <> · {salary}</>}
          </p>
        </div>
        <div className="row">
          <label className="inline-label">
            Status
            <select
              value={app.status}
              onChange={(e) => update.mutate({ status: e.target.value as Status })}
              disabled={update.isPending}
            >
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {STATUS_LABEL[s]}
                </option>
              ))}
            </select>
          </label>
          <button className="btn" onClick={() => setEditing((x) => !x)}>
            {editing ? 'Cancel' : 'Edit'}
          </button>
          <button className="btn btn-danger" onClick={remove} disabled={del.isPending}>
            Delete
          </button>
        </div>
      </div>
      {update.error && <p className="error">{update.error.message}</p>}

      <div className="detail-grid">
        <div className="stack">
          <section className="card">
            {editing ? (
              <ApplicationForm
                key={app.updated_at}
                initial={toForm(app)}
                submitLabel="Save changes"
                showStatus={false}
                onSubmit={async (input) => {
                  const { status: _ignored, ...rest } = input
                  void _ignored
                  await update.mutateAsync(rest)
                  setEditing(false)
                }}
              />
            ) : (
              <>
                <dl className="facts">
                  <div>
                    <dt>Status</dt>
                    <dd>
                      <StatusBadge status={app.status} />
                    </dd>
                  </div>
                  <div>
                    <dt>Applied</dt>
                    <dd>{formatDate(app.applied_date)}</dd>
                  </div>
                  <div>
                    <dt>Follow up</dt>
                    <dd>{formatDate(app.follow_up_date)}</dd>
                  </div>
                  <div>
                    <dt>Link</dt>
                    <dd>
                      {app.url ? (
                        <a href={app.url} target="_blank" rel="noreferrer">
                          Open posting ↗
                        </a>
                      ) : (
                        '—'
                      )}
                    </dd>
                  </div>
                </dl>
                <h3>Job description</h3>
                {app.job_description ? (
                  <pre className="jd">{app.job_description}</pre>
                ) : (
                  <p className="muted">No description saved. Click Edit to paste one.</p>
                )}
              </>
            )}
          </section>
          <MatchCard app={app} />
          <Notes app={app} />
        </div>
        <div className="stack">
          <Contacts app={app} />
          <Timeline app={app} />
        </div>
      </div>
    </div>
  )
}

function MatchCard({ app }: { app: Application }) {
  const match = useMatch()
  const hasJD = app.job_description.trim().length >= 20
  return (
    <section className="card">
      <div className="card-header">
        <h3>Resume match</h3>
        <button
          className="btn btn-sm"
          disabled={!hasJD || match.isPending}
          onClick={() => match.mutate({ job_description: app.job_description })}
        >
          {match.isPending ? 'Checking…' : match.data ? 'Re-check' : 'Check match'}
        </button>
      </div>
      {!hasJD && <p className="muted small">Add a job description to compare it with your resume.</p>}
      {match.error && (
        <p className="error small">
          {match.error.message} {match.error.message.includes('resume') && <Link to="/ai">Add resume →</Link>}
        </p>
      )}
      {match.data && <MatchResultView result={match.data} />}
    </section>
  )
}

function Notes({ app }: { app: Application }) {
  const add = useAddNote(app.id)
  const del = useDeleteNote(app.id)
  const [text, setText] = useState('')

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!text.trim()) return
    await add.mutateAsync(text.trim())
    setText('')
  }

  return (
    <section className="card">
      <h3>Notes</h3>
      <form onSubmit={submit} className="form">
        <textarea
          rows={3}
          placeholder="Interview questions, recruiter call notes, salary chat…"
          value={text}
          onChange={(e) => setText(e.target.value)}
          aria-label="New note"
        />
        <div className="form-actions">
          <button className="btn btn-primary btn-sm" disabled={add.isPending || !text.trim()}>
            Add note
          </button>
        </div>
      </form>
      {app.notes.length === 0 && <p className="muted small">No notes yet.</p>}
      <ul className="notes">
        {app.notes.map((n) => (
          <li key={n.id}>
            <p>{n.content}</p>
            <div className="note-meta">
              <span className="muted small">{formatDateTime(n.created_at)}</span>
              <button className="link-btn small" onClick={() => del.mutate(n.id)}>
                Delete
              </button>
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Contacts({ app }: { app: Application }) {
  const add = useAddContact(app.id)
  const del = useDeleteContact(app.id)
  const [open, setOpen] = useState(false)
  const [c, setC] = useState({ name: '', title: '', email: '', linkedin: '' })

  async function submit(e: FormEvent) {
    e.preventDefault()
    await add.mutateAsync(c)
    setC({ name: '', title: '', email: '', linkedin: '' })
    setOpen(false)
  }

  return (
    <section className="card">
      <div className="card-header">
        <h3>Contacts</h3>
        <button className="btn btn-sm" onClick={() => setOpen((x) => !x)}>
          {open ? 'Cancel' : '+ Add'}
        </button>
      </div>
      {open && (
        <form onSubmit={submit} className="form">
          <input required placeholder="Name *" value={c.name} onChange={(e) => setC({ ...c, name: e.target.value })} />
          <input placeholder="Title (e.g. Recruiter)" value={c.title} onChange={(e) => setC({ ...c, title: e.target.value })} />
          <input type="email" placeholder="Email" value={c.email} onChange={(e) => setC({ ...c, email: e.target.value })} />
          <input type="url" placeholder="LinkedIn URL" value={c.linkedin} onChange={(e) => setC({ ...c, linkedin: e.target.value })} />
          {add.error && <p className="error small">{add.error.message}</p>}
          <button className="btn btn-primary btn-sm" disabled={add.isPending}>
            Save contact
          </button>
        </form>
      )}
      {app.contacts.length === 0 && !open && <p className="muted small">No contacts yet.</p>}
      <ul className="contacts">
        {app.contacts.map((p) => (
          <li key={p.id}>
            <div>
              <strong>{p.name}</strong>
              {p.title && <span className="muted"> · {p.title}</span>}
            </div>
            <div className="small">
              {p.email && <a href={`mailto:${p.email}`}>{p.email}</a>}
              {p.linkedin && (
                <>
                  {p.email && ' · '}
                  <a href={p.linkedin} target="_blank" rel="noreferrer">
                    LinkedIn ↗
                  </a>
                </>
              )}
            </div>
            <button className="link-btn small" onClick={() => del.mutate(p.id)}>
              Remove
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Timeline({ app }: { app: Application }) {
  return (
    <section className="card">
      <h3>History</h3>
      <ol className="timeline">
        {[...app.status_changes].reverse().map((c, i) => (
          <li key={i}>
            <StatusBadge status={c.to_status} />
            <span className="muted small">
              {c.from_status ? `from ${STATUS_LABEL[c.from_status]} · ` : 'created · '}
              {formatDateTime(c.changed_at)}
            </span>
          </li>
        ))}
      </ol>
    </section>
  )
}
