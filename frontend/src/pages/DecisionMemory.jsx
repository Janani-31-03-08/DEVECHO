import React, { useEffect, useState } from 'react'
import { decisionMemoryApi } from '../api/services.js'

export default function DecisionMemory() {
  const [decisions, setDecisions] = useState([])
  const [selected, setSelected] = useState(null)
  const [filterText, setFilterText] = useState('')
  const [aiQuery, setAiQuery] = useState('')
  const [aiResult, setAiResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [querying, setQuerying] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    decisionMemoryApi
      .list()
      .then((data) => {
        const list = Array.isArray(data) ? data : []
        setDecisions(list)
        if (list.length > 0) setSelected(list[0])
      })
      .catch((err) => setError(err.message || 'Failed to load decisions.'))
      .finally(() => setLoading(false))
  }, [])

  const handleQuery = async (e) => {
    e.preventDefault()
    if (!aiQuery.trim() || querying) return
    setQuerying(true)
    setError('')
    try {
      const res = await decisionMemoryApi.query(aiQuery.trim())
      setAiResult(res)
    } catch (err) {
      setError(err.message || 'Decision query failed.')
    } finally {
      setQuerying(false)
    }
  }

  const filtered = decisions.filter(
    (d) =>
      (d.decision_title || '').toLowerCase().includes(filterText.toLowerCase()) ||
      (d.decision_id || '').toLowerCase().includes(filterText.toLowerCase()) ||
      (d.chosen_technology || '').toLowerCase().includes(filterText.toLowerCase())
  )

  return (
    <div>
      <div className="page-header">
        <h1>Decision Memory</h1>
        <p>Browse stored technical decisions and query rationale with citations.</p>
      </div>

      {error && (
        <div className="list-item" style={{ marginBottom: 14, borderColor: '#d9534f', color: '#a94442' }}>
          ⚠️ {error}
        </div>
      )}

      <form onSubmit={handleQuery} style={{ display: 'flex', gap: 10, marginBottom: 16 }}>
        <input
          className="input-field"
          placeholder="Ask Decision Memory (e.g., Why was PostgreSQL selected?)"
          value={aiQuery}
          onChange={(e) => setAiQuery(e.target.value)}
        />
        <button type="submit" className="btn-primary" disabled={querying}>
          {querying ? 'Querying...' : 'Ask'}
        </button>
      </form>

      {aiResult && (
        <div className="card" style={{ marginBottom: 16 }}>
          <h3>Decision Answer ({aiResult.status})</h3>
          <p style={{ fontSize: 13, marginBottom: 8 }}>{aiResult.answer}</p>
          {aiResult.sources?.length > 0 && (
            <div style={{ fontSize: 12, color: '#75578f' }}>
              Sources:{' '}
              {aiResult.sources
                .map((s) => `${s.filename || s.document_id}${s.page_number ? ` (p.${s.page_number})` : ''}`)
                .join(', ')}
            </div>
          )}
        </div>
      )}

      <div style={{ marginBottom: 14 }}>
        <input
          className="input-field"
          placeholder="Filter stored decisions..."
          value={filterText}
          onChange={(e) => setFilterText(e.target.value)}
        />
      </div>

      <div className="card-grid">
        <div className="card">
          <h3>Stored Decisions ({filtered.length})</h3>
          {loading ? (
            <p className="list-item">⏳ Loading...</p>
          ) : (
            <ul className="list-stack">
              {filtered.map((d) => (
                <li
                  key={d.decision_id}
                  className="list-item"
                  style={{
                    cursor: 'pointer',
                    borderColor: selected?.decision_id === d.decision_id ? '#8538db' : '#efe4ff',
                  }}
                  onClick={() => setSelected(d)}
                >
                  <strong>{d.decision_title || d.decision_id}</strong>
                  {d.chosen_technology || 'N/A'} • {d.filename || d.document_id}
                </li>
              ))}
              {filtered.length === 0 && (
                <li className="list-item">No stored decisions found.</li>
              )}
            </ul>
          )}
        </div>

        <div className="card">
          <h3>Decision Details</h3>
          {selected ? (
            <pre style={{ whiteSpace: 'pre-wrap', fontSize: 12, fontFamily: 'inherit' }}>
              {selected.text}
            </pre>
          ) : (
            <p className="list-item">Select a decision to view details.</p>
          )}
        </div>
      </div>
    </div>
  )
}
