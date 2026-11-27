import type { MatchResult } from '../types'

export default function MatchResultView({ result }: { result: MatchResult }) {
  const tone = result.score >= 75 ? 'good' : result.score >= 45 ? 'ok' : 'low'
  return (
    <div className="match">
      <div className={`score score-${tone}`} aria-label={`Match score ${result.score} out of 100`}>
        <span className="score-num">{result.score}</span>
        <span className="score-of">/100</span>
      </div>
      <div className="match-body">
        <p>{result.summary}</p>
        {result.matched_keywords.length > 0 && (
          <div className="chips">
            <span className="chips-label">You have</span>
            {result.matched_keywords.map((k) => (
              <span key={k} className="chip chip-good">
                ✓ {k}
              </span>
            ))}
          </div>
        )}
        {result.missing_keywords.length > 0 && (
          <div className="chips">
            <span className="chips-label">Missing</span>
            {result.missing_keywords.map((k) => (
              <span key={k} className="chip chip-missing">
                + {k}
              </span>
            ))}
          </div>
        )}
        <p className="muted small">
          {result.source === 'llm' ? 'Scored by AI.' : 'Scored by keyword matching (no AI key set).'}
        </p>
      </div>
    </div>
  )
}
