// Charts use Recharts. All three are single-series, so there's no legend:
// each chart's title names what it shows. Hover any bar for a tooltip.

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useStats } from '../api/hooks'
import { STATUS_LABEL, percent } from '../lib/format'
import { STATUSES } from '../types'

const SERIES = '#257de0'
const GRID = '#e8e8e8'
const AXIS = '#666666'

const tooltipStyle = {
  contentStyle: { borderRadius: 8, border: '1px solid #e2e2e2', fontSize: 13 },
  cursor: { fill: 'rgba(0,0,0,0.04)' },
}

function Tile({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="card tile">
      <div className="tile-label">{label}</div>
      <div className="tile-value">{value}</div>
      {hint && <div className="muted small">{hint}</div>}
    </div>
  )
}

const ADVICE: Record<string, string> = {
  applied:
    "Most applications don't get a reply. Try tailoring your resume to each posting (AI Tools page), getting referrals, and applying earlier after a job is posted.",
  oa: 'You get assessments but not interviews. Practice timed LeetCode mediums and read the problem twice before coding.',
  interview:
    'You get interviews but not offers. Do mock interviews, prepare STAR stories, and review system design basics.',
}

export default function StatsPage() {
  const { data: s, isLoading, error } = useStats()
  if (isLoading) return <p className="muted">Loading…</p>
  if (error || !s) return <p className="error">{error?.message}</p>

  const weekly = s.per_week.map((w) => ({
    week: new Date(`${w.week_start}T00:00:00`).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }),
    count: w.count,
  }))
  const funnel = s.funnel.map((f) => ({ stage: STATUS_LABEL[f.status], count: f.count }))
  const byStatus = STATUSES.map((st) => ({ status: STATUS_LABEL[st], count: s.by_status[st] ?? 0 }))

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Stats</h1>
          <p className="muted">How your search is going, and where it gets stuck.</p>
        </div>
      </div>

      <div className="tiles">
        <Tile label="Total applications" value={String(s.total)} />
        <Tile label="Active" value={String(s.active)} hint="Applied, OA or interviewing" />
        <Tile label="Response rate" value={percent(s.response_rate)} hint="Got any reply" />
        <Tile label="Interview rate" value={percent(s.interview_rate)} />
        <Tile label="Offer rate" value={percent(s.offer_rate)} />
      </div>

      {s.stuck_stage && (
        <div className="card insight">
          <strong>Biggest drop-off: after “{STATUS_LABEL[s.stuck_stage]}”.</strong>
          <p>{ADVICE[s.stuck_stage]}</p>
        </div>
      )}

      {s.total === 0 ? (
        <div className="card empty-state">
          <p className="muted">Add some applications to see charts here.</p>
        </div>
      ) : (
        <div className="charts">
          <section className="card chart-card">
            <h3>Applications per week</h3>
            <p className="muted small">Last 12 weeks, by applied date</p>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={weekly} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                <CartesianGrid vertical={false} stroke={GRID} />
                <XAxis dataKey="week" tick={{ fill: AXIS, fontSize: 12 }} tickLine={false} axisLine={{ stroke: GRID }} />
                <YAxis allowDecimals={false} tick={{ fill: AXIS, fontSize: 12 }} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} formatter={(v) => [v, 'Applications']} />
                <Bar dataKey="count" fill={SERIES} radius={[4, 4, 0, 0]} maxBarSize={28} />
              </BarChart>
            </ResponsiveContainer>
          </section>

          <section className="card chart-card">
            <h3>Funnel</h3>
            <p className="muted small">Applications that reached each stage</p>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={funnel} layout="vertical" margin={{ top: 8, right: 24, left: 16, bottom: 0 }}>
                <CartesianGrid horizontal={false} stroke={GRID} />
                <XAxis type="number" allowDecimals={false} tick={{ fill: AXIS, fontSize: 12 }} tickLine={false} axisLine={false} />
                <YAxis type="category" dataKey="stage" width={120} tick={{ fill: AXIS, fontSize: 12 }} tickLine={false} axisLine={{ stroke: GRID }} />
                <Tooltip {...tooltipStyle} formatter={(v) => [v, 'Applications']} />
                <Bar dataKey="count" fill={SERIES} radius={[0, 4, 4, 0]} maxBarSize={28} label={{ position: 'right', fill: '#191919', fontSize: 12 }} />
              </BarChart>
            </ResponsiveContainer>
          </section>

          <section className="card chart-card">
            <h3>Current status</h3>
            <p className="muted small">Where every application is right now</p>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={byStatus} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                <CartesianGrid vertical={false} stroke={GRID} />
                <XAxis dataKey="status" tick={{ fill: AXIS, fontSize: 11 }} tickLine={false} axisLine={{ stroke: GRID }} interval={0} />
                <YAxis allowDecimals={false} tick={{ fill: AXIS, fontSize: 12 }} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} formatter={(v) => [v, 'Applications']} />
                <Bar dataKey="count" fill={SERIES} radius={[4, 4, 0, 0]} maxBarSize={36} />
              </BarChart>
            </ResponsiveContainer>
          </section>

          <section className="card chart-card">
            <h3>Table view</h3>
            <table className="table">
              <thead>
                <tr>
                  <th>Stage</th>
                  <th>Reached</th>
                  <th>Now in stage</th>
                </tr>
              </thead>
              <tbody>
                {STATUSES.map((st) => (
                  <tr key={st}>
                    <td>{STATUS_LABEL[st]}</td>
                    <td>{s.funnel.find((f) => f.status === st)?.count ?? '—'}</td>
                    <td>{s.by_status[st] ?? 0}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </div>
      )}
    </div>
  )
}
