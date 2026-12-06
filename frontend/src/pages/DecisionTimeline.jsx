import React, { useEffect, useState } from 'react'
import { dashboardApi } from '../api/services.js'

export default function DecisionTimeline() {
  const [events, setEvents] = useState([])
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    dashboardApi
      .getDecisionTimeline()
      .then((data) => setEvents(Array.isArray(data) ? data : data?.timeline || []))
      .catch((err) => setError(err.message || 'Failed to load decision timeline.'))
      .finally(() => setLoading(false))
  }, [])

  const filtered = events.filter(
    (e) =>
      (e.title || '').toLowerCase().includes(query.toLowerCase()) ||
      (e.topic || '').toLowerCase().includes(query.toLowerCase())
  )

  return (
    <div>
      <div className="page-header">
        <h1>Decision Timeline</h1>
        <p>Chronological engineering decisions from the backend.</p>
      </div>

      {error && (
        <div className="list-item" style={{ marginBottom: 14, borderColor: '#d9534f', color: '#a94442' }}>
          ⚠️ {error}
        </div>
      )}

      <div style={{ marginBottom: 16 }}>
        <input
          className="input-field"
          placeholder="Filter timeline by title or topic..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      <div className="card">
        {loading ? (
          <p className="list-item">⏳ Loading timeline...</p>
        ) : (
          <ul className="list-stack">
            {filtered.map((d, idx) => (
              <li className="list-item" key={d.id || idx}>
                <strong>
                  {d.decision_date || d.created_at || 'Undated'} — {d.title}
                </strong>
                {d.description || d.evidence_excerpt || d.topic}
              </li>
            ))}
            {filtered.length === 0 && (
              <li className="list-item">No timeline events found.</li>
            )}
          </ul>
        )}
      </div>
    </div>
  )
}
