import { Link } from 'react-router-dom'
import { useReminderAction, useReminders } from '../api/hooks'

export default function RemindersBanner() {
  const { data } = useReminders()
  const action = useReminderAction()
  if (!data?.length) return null

  return (
    <section className="card reminders" aria-label="Follow-ups due">
      <h3>⏰ Follow-ups due ({data.length})</h3>
      <ul>
        {data.map((r) => (
          <li key={r.id}>
            <Link to={`/applications/${r.id}`}>
              <strong>{r.company}</strong>: {r.role}
            </Link>
            <span className="muted small">
              {r.days_overdue === 0 ? 'due today' : `${r.days_overdue} day(s) overdue`}
            </span>
            <span className="row-actions">
              <button
                className="btn btn-sm"
                disabled={action.isPending}
                onClick={() => action.mutate({ id: r.id, action: 'snooze' })}
              >
                Snooze 7d
              </button>
              <button
                className="btn btn-sm btn-ghost"
                disabled={action.isPending}
                onClick={() => action.mutate({ id: r.id, action: 'dismiss' })}
              >
                Done
              </button>
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}
