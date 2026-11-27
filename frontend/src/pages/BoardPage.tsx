import { useMemo, useState } from 'react'
import { useApplications, useCreateApplication, useMoveApplication } from '../api/hooks'
import ApplicationForm from '../components/ApplicationForm'
import KanbanBoard from '../components/KanbanBoard'
import Modal from '../components/Modal'
import RemindersBanner from '../components/RemindersBanner'

export default function BoardPage() {
  const { data, isLoading, error } = useApplications()
  const move = useMoveApplication()
  const create = useCreateApplication()
  const [showNew, setShowNew] = useState(false)
  const [search, setSearch] = useState('')

  // Search filters on the client: the whole board is already loaded.
  const apps = useMemo(() => {
    const q = search.trim().toLowerCase()
    if (!data || !q) return data ?? []
    return data.filter((a) => `${a.company} ${a.role} ${a.location}`.toLowerCase().includes(q))
  }, [data, search])

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Applications</h1>
          <p className="muted">Drag cards between columns as things progress.</p>
        </div>
        <div className="row">
          <input
            className="search"
            type="search"
            placeholder="Search company, role, location…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            aria-label="Search applications"
          />
          <button className="btn btn-primary" onClick={() => setShowNew(true)}>
            + New application
          </button>
        </div>
      </div>

      <RemindersBanner />
      {move.error && <p className="error">Couldn't move that card: {move.error.message}</p>}

      {isLoading && <p className="muted">Loading…</p>}
      {error && <p className="error">{error.message}</p>}
      {data && data.length === 0 && (
        <div className="card empty-state">
          <h3>No applications yet</h3>
          <p className="muted">Add your first one. Paste a job link and JobTrack fills in the details.</p>
          <button className="btn btn-primary" onClick={() => setShowNew(true)}>
            + Add application
          </button>
        </div>
      )}
      {data && data.length > 0 && (
        <KanbanBoard apps={apps} onMove={(id, status, position) => move.mutate({ id, status, position })} />
      )}

      {showNew && (
        <Modal title="New application" onClose={() => setShowNew(false)}>
          <ApplicationForm
            submitLabel="Add application"
            showAutofill
            onSubmit={async (input) => {
              await create.mutateAsync(input)
              setShowNew(false)
            }}
          />
        </Modal>
      )}
    </div>
  )
}
