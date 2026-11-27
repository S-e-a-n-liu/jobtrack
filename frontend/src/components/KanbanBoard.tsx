// Drag-and-drop board built on the browser's native HTML5 drag events (no library).
//
// How a drop works:
//   1. onDragStart: remember which card is being dragged.
//   2. onDragOver (column): compare the mouse Y with each card's middle to work out
//      the index it would land at, and show a placeholder line there.
//   3. onDrop: call onMove(id, status, index). The parent does an optimistic update.

import { useState, type DragEvent } from 'react'
import { Link } from 'react-router-dom'
import { STATUS_LABEL, daysUntil, formatSalary } from '../lib/format'
import { STATUSES, type ApplicationSummary, type Status } from '../types'

interface Props {
  apps: ApplicationSummary[]
  onMove: (id: number, status: Status, position: number) => void
}

export default function KanbanBoard({ apps, onMove }: Props) {
  const [dragId, setDragId] = useState<number | null>(null)
  const [hover, setHover] = useState<{ status: Status; index: number } | null>(null)

  const columns = STATUSES.map((status) => ({
    status,
    cards: apps.filter((a) => a.status === status).sort((a, b) => a.position - b.position),
  }))

  function dropIndex(e: DragEvent<HTMLElement>): number {
    const cards = Array.from(e.currentTarget.querySelectorAll<HTMLElement>('[data-card-id]')).filter(
      (el) => Number(el.dataset.cardId) !== dragId,
    )
    const i = cards.findIndex((el) => {
      const r = el.getBoundingClientRect()
      return e.clientY < r.top + r.height / 2
    })
    return i === -1 ? cards.length : i
  }

  function handleDrop(e: DragEvent<HTMLElement>, status: Status) {
    e.preventDefault()
    const id = dragId ?? Number(e.dataTransfer.getData('text/plain'))
    if (id) onMove(id, status, dropIndex(e))
    setDragId(null)
    setHover(null)
  }

  return (
    <div className="board">
      {columns.map(({ status, cards }) => {
        const visible = cards.filter((c) => c.id !== dragId)
        return (
          <section
            key={status}
            className={`column column-${status} ${hover?.status === status ? 'column-hover' : ''}`}
            aria-label={STATUS_LABEL[status]}
            onDragOver={(e) => {
              e.preventDefault()
              e.dataTransfer.dropEffect = 'move'
              const index = dropIndex(e)
              if (hover?.status !== status || hover.index !== index) setHover({ status, index })
            }}
            onDragLeave={(e) => {
              if (!e.currentTarget.contains(e.relatedTarget as Node)) setHover(null)
            }}
            onDrop={(e) => handleDrop(e, status)}
          >
            <header className="column-header">
              <span>{STATUS_LABEL[status]}</span>
              <span className="count">{cards.length}</span>
            </header>
            <div className="column-body">
              {visible.map((card, i) => (
                <div key={card.id}>
                  {hover?.status === status && hover.index === i && dragId != null && (
                    <div className="drop-line" />
                  )}
                  <Card
                    card={card}
                    onDragStart={(e) => {
                      e.dataTransfer.setData('text/plain', String(card.id))
                      e.dataTransfer.effectAllowed = 'move'
                      // Delay so the browser snapshots the card before we hide it.
                      requestAnimationFrame(() => setDragId(card.id))
                    }}
                    onDragEnd={() => {
                      setDragId(null)
                      setHover(null)
                    }}
                  />
                </div>
              ))}
              {hover?.status === status && hover.index >= visible.length && dragId != null && (
                <div className="drop-line" />
              )}
              {cards.length === 0 && <p className="empty">Drop cards here</p>}
            </div>
          </section>
        )
      })}
    </div>
  )
}

function Card({
  card,
  onDragStart,
  onDragEnd,
}: {
  card: ApplicationSummary
  onDragStart: (e: DragEvent<HTMLElement>) => void
  onDragEnd: () => void
}) {
  const salary = formatSalary(card.salary_min, card.salary_max)
  const days = card.follow_up_date ? daysUntil(card.follow_up_date) : null

  return (
    <Link
      to={`/applications/${card.id}`}
      className="kcard"
      data-card-id={card.id}
      draggable
      onDragStart={onDragStart}
      onDragEnd={onDragEnd}
    >
      <div className="kcard-company">{card.company}</div>
      <div className="kcard-role">{card.role}</div>
      <div className="kcard-meta">
        {card.location && <span>📍 {card.location}</span>}
        {salary && <span>💰 {salary}</span>}
      </div>
      {days !== null && (
        <div className={`kcard-followup ${days <= 0 ? 'due' : ''}`}>
          {days < 0 ? `Follow up overdue by ${-days}d` : days === 0 ? 'Follow up today' : `Follow up in ${days}d`}
        </div>
      )}
    </Link>
  )
}
