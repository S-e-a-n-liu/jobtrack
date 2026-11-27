// The add/edit form. Used in the "New application" modal and on the detail page.

import { useState, type FormEvent } from 'react'
import { useExtract } from '../api/hooks'
import { STATUS_LABEL, numOrNull } from '../lib/format'
import { STATUSES, type ApplicationInput } from '../types'
import { emptyForm, toInput, type FormValues } from './formValues'

interface Props {
  initial?: FormValues
  submitLabel: string
  onSubmit: (input: ApplicationInput) => Promise<unknown>
  showAutofill?: boolean
  showStatus?: boolean
}

export default function ApplicationForm({
  initial = emptyForm,
  submitLabel,
  onSubmit,
  showAutofill = false,
  showStatus = true,
}: Props) {
  const [v, setV] = useState<FormValues>(initial)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [importText, setImportText] = useState('')
  const extract = useExtract()

  const set = (field: keyof FormValues) => (e: { target: { value: string } }) =>
    setV((prev) => ({ ...prev, [field]: e.target.value }))

  async function autofill() {
    const value = importText.trim()
    if (!value) return
    const isUrl = /^https?:\/\//i.test(value)
    try {
      const r = await extract.mutateAsync(isUrl ? { url: value } : { text: value })
      setV((prev) => ({
        ...prev,
        company: r.company || prev.company,
        role: r.role || prev.role,
        location: r.location || prev.location,
        url: isUrl ? value : prev.url,
        job_description: r.job_description || prev.job_description,
      }))
    } catch {
      /* error shown below via extract.error */
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    const min = numOrNull(v.salary_min)
    const max = numOrNull(v.salary_max)
    if (min != null && max != null && min > max) {
      setError('Minimum salary is higher than maximum.')
      return
    }
    setSaving(true)
    try {
      await onSubmit(toInput(v))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setSaving(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="form">
      {showAutofill && (
        <div className="autofill">
          <label htmlFor="import">✨ Auto-fill from a job link or pasted posting</label>
          <div className="row">
            <textarea
              id="import"
              rows={importText.includes('\n') ? 4 : 1}
              placeholder="https://… or paste the posting text"
              value={importText}
              onChange={(e) => setImportText(e.target.value)}
            />
            <button
              type="button"
              className="btn"
              onClick={autofill}
              disabled={extract.isPending || !importText.trim()}
            >
              {extract.isPending ? 'Reading…' : 'Auto-fill'}
            </button>
          </div>
          {extract.error && <p className="error small">{extract.error.message}</p>}
          {extract.data && (
            <p className="muted small">
              Filled using {extract.data.source === 'llm' ? 'AI' : 'basic parsing'}. Double-check the fields.
            </p>
          )}
        </div>
      )}

      <div className="grid-2">
        <label>
          Company *
          <input required value={v.company} onChange={set('company')} maxLength={255} />
        </label>
        <label>
          Role *
          <input required value={v.role} onChange={set('role')} maxLength={255} />
        </label>
        <label>
          Location
          <input value={v.location} onChange={set('location')} placeholder="Toronto, ON / Remote" />
        </label>
        <label>
          Job link
          <input type="url" value={v.url} onChange={set('url')} placeholder="https://" />
        </label>
        <label>
          Salary min (CAD/yr)
          <input type="number" min={0} value={v.salary_min} onChange={set('salary_min')} />
        </label>
        <label>
          Salary max (CAD/yr)
          <input type="number" min={0} value={v.salary_max} onChange={set('salary_max')} />
        </label>
        {showStatus && (
          <label>
            Status
            <select value={v.status} onChange={set('status')}>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {STATUS_LABEL[s]}
                </option>
              ))}
            </select>
          </label>
        )}
        <label>
          Applied on
          <input type="date" value={v.applied_date} onChange={set('applied_date')} />
        </label>
        <label>
          Follow up on
          <input type="date" value={v.follow_up_date} onChange={set('follow_up_date')} />
          <span className="hint">Leave empty to auto-set 7 days after applying.</span>
        </label>
      </div>
      <label>
        Job description
        <textarea rows={6} value={v.job_description} onChange={set('job_description')} />
      </label>

      {error && <p className="error">{error}</p>}
      <div className="form-actions">
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? 'Saving…' : submitLabel}
        </button>
      </div>
    </form>
  )
}
