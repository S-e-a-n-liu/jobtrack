import { useState } from 'react'
import { useAIStatus, useMatch, useResume, useSaveResume, useTailor } from '../api/hooks'
import MatchResultView from '../components/MatchResultView'

export default function AiToolsPage() {
  const resume = useResume()
  if (resume.isLoading) return <p className="muted">Loading…</p>
  if (resume.error) return <p className="error">{resume.error.message}</p>
  // Mount the tools only once the saved resume is loaded, so it can be the initial state.
  return <AiTools savedResume={resume.data?.resume_text ?? ''} />
}

function AiTools({ savedResume }: { savedResume: string }) {
  const status = useAIStatus()
  const save = useSaveResume()
  const match = useMatch()
  const tailor = useTailor()

  const [resumeText, setResumeText] = useState(savedResume)
  const [jd, setJd] = useState('')
  const [copied, setCopied] = useState(false)

  const dirty = resumeText !== savedResume
  const canRun = jd.trim().length >= 20 && resumeText.trim().length > 0
  const body = { job_description: jd, resume_text: resumeText }

  async function copyBullets() {
    if (!tailor.data) return
    await navigator.clipboard.writeText(tailor.data.bullets.map((b) => `• ${b}`).join('\n'))
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>AI Tools</h1>
          <p className="muted">Compare your resume to a job, then get bullet points tailored to it.</p>
        </div>
        {status.data && (
          <span className={`pill ${status.data.llm_enabled ? 'pill-good' : ''}`}>
            {status.data.llm_enabled ? `AI: ${status.data.model}` : 'Offline mode: keyword matching'}
          </span>
        )}
      </div>

      {status.data && !status.data.llm_enabled && (
        <div className="card insight">
          No LLM API key is set, so JobTrack uses a built-in keyword matcher. Set <code>LLM_API_KEY</code> in{' '}
          <code>.env</code> for full AI scoring and real bullet rewrites.
        </div>
      )}

      <div className="ai-grid">
        <section className="card">
          <div className="card-header">
            <h3>Your resume</h3>
            <button
              className="btn btn-sm"
              disabled={!dirty || save.isPending}
              onClick={() => save.mutate(resumeText)}
            >
              {save.isPending ? 'Saving…' : dirty ? 'Save' : 'Saved'}
            </button>
          </div>
          <textarea
            rows={16}
            aria-label="Resume text"
            placeholder="Paste your resume as plain text…"
            value={resumeText}
            onChange={(e) => setResumeText(e.target.value)}
          />
          {save.error && <p className="error small">{save.error.message}</p>}
        </section>

        <section className="card">
          <h3>Job description</h3>
          <textarea
            rows={16}
            aria-label="Job description"
            placeholder="Paste the job posting…"
            value={jd}
            onChange={(e) => setJd(e.target.value)}
          />
        </section>
      </div>

      <div className="row ai-actions">
        <button className="btn btn-primary" disabled={!canRun || match.isPending} onClick={() => match.mutate(body)}>
          {match.isPending ? 'Scoring…' : 'Score match'}
        </button>
        <button className="btn" disabled={!canRun || tailor.isPending} onClick={() => tailor.mutate({ ...body, count: 5 })}>
          {tailor.isPending ? 'Writing…' : 'Tailor bullets'}
        </button>
        {!canRun && <span className="muted small">Paste a resume and a job description (20+ characters) first.</span>}
      </div>

      {(match.error || tailor.error) && <p className="error">{(match.error || tailor.error)?.message}</p>}

      {match.data && (
        <section className="card">
          <h3>Match score</h3>
          <MatchResultView result={match.data} />
        </section>
      )}

      {tailor.data && (
        <section className="card">
          <div className="card-header">
            <h3>{tailor.data.source === 'llm' ? 'Tailored bullets' : 'Suggestions'}</h3>
            <button className="btn btn-sm" onClick={copyBullets}>
              {copied ? 'Copied ✓' : 'Copy'}
            </button>
          </div>
          <ul className="bullets">
            {tailor.data.bullets.map((b, i) => (
              <li key={i}>{b}</li>
            ))}
          </ul>
          {tailor.data.source === 'llm' && (
            <p className="muted small">AI can make mistakes. Only keep bullets that are true for you.</p>
          )}
        </section>
      )}
    </div>
  )
}
