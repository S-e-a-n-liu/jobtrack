import { numOrNull } from '../lib/format'
import type { ApplicationInput, Status } from '../types'

export interface FormValues {
  company: string
  role: string
  location: string
  url: string
  salary_min: string
  salary_max: string
  status: Status
  applied_date: string
  follow_up_date: string
  job_description: string
}

export const emptyForm: FormValues = {
  company: '',
  role: '',
  location: '',
  url: '',
  salary_min: '',
  salary_max: '',
  status: 'applied',
  applied_date: '',
  follow_up_date: '',
  job_description: '',
}

export function toInput(v: FormValues): ApplicationInput {
  return {
    company: v.company.trim(),
    role: v.role.trim(),
    location: v.location.trim(),
    url: v.url.trim(),
    salary_min: numOrNull(v.salary_min),
    salary_max: numOrNull(v.salary_max),
    status: v.status,
    applied_date: v.applied_date || null,
    follow_up_date: v.follow_up_date || null,
    job_description: v.job_description,
  }
}
