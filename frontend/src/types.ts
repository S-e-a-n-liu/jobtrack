// These mirror the Pydantic schemas in backend/app/schemas.py.
// If you change one side, change the other.

export const STATUSES = ['wishlist', 'applied', 'oa', 'interview', 'offer', 'rejected'] as const
export type Status = (typeof STATUSES)[number]

export interface User {
  id: number
  email: string
  full_name: string
  email_reminders: boolean
  has_resume: boolean
  created_at: string
}

export interface ApplicationSummary {
  id: number
  company: string
  role: string
  location: string
  status: Status
  position: number
  applied_date: string | null
  follow_up_date: string | null
  salary_min: number | null
  salary_max: number | null
  updated_at: string
}

export interface Note {
  id: number
  content: string
  created_at: string
}

export interface Contact {
  id: number
  name: string
  title: string
  email: string
  linkedin: string
}

export interface StatusChange {
  from_status: Status | null
  to_status: Status
  changed_at: string
}

export interface Application extends ApplicationSummary {
  url: string
  job_description: string
  reminder_sent: boolean
  created_at: string
  notes: Note[]
  contacts: Contact[]
  status_changes: StatusChange[]
}

export interface ApplicationInput {
  company: string
  role: string
  location?: string
  url?: string
  salary_min?: number | null
  salary_max?: number | null
  job_description?: string
  status?: Status
  applied_date?: string | null
  follow_up_date?: string | null
}

export interface Stats {
  total: number
  active: number
  by_status: Record<Status, number>
  per_week: { week_start: string; count: number }[]
  funnel: { status: Status; count: number }[]
  response_rate: number
  interview_rate: number
  offer_rate: number
  stuck_stage: Status | null
}

export interface Reminder {
  id: number
  company: string
  role: string
  status: Status
  follow_up_date: string
  days_overdue: number
}

export interface MatchResult {
  score: number
  matched_keywords: string[]
  missing_keywords: string[]
  summary: string
  source: 'llm' | 'keyword'
}

export interface TailorResult {
  bullets: string[]
  source: 'llm' | 'keyword'
}

export interface ExtractResult {
  company: string
  role: string
  location: string
  job_description: string
  source: 'llm' | 'keyword'
}

export interface AIStatus {
  llm_enabled: boolean
  model: string | null
}
