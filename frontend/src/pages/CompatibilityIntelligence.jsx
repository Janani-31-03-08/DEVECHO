import React, { useEffect, useState } from 'react'
import { compatibilityApi } from '../api/services.js'

export default function CompatibilityIntelligence() {
  const [records, setRecords] = useState([])
  const [selected, setSelected] = useState(null)
  const [filterText, setFilterText] = useState('')
  const [aiQuery, setAiQuery] = useState('')
  const [aiResult, setAiResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [querying, setQuerying] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    compatibilityApi
      .list()
      .then((data) => {
        const list = Array.isArray(data) ? data : []
        setRecords(list)
        if (list.length > 0) setSelected(list[0])
      })
      .catch((err) => setError(err.message || 'Failed to load compatibility records.'))
      .finally(() => setLoading(false))
  }, [])

  const handleQuery = async (e) => {
    e.preventDefault()
    if (!aiQuery.trim() || querying) return
    setQuerying(true)
    setError('')
    try {
      const res = await compatibilityApi.query(aiQuery.trim())
      setAiResult(res)
    } catch (err) {
      setError(err.message || 'Compatibility query failed.')
    } finally {
      setQuerying(false)
    }
  }

  const filtered = records.filter(
    (r) =>
      (r.technology_name || '').toLowerCase().includes(filterText.toLowerCase()) ||
      (r.version || '').toLowerCase().includes(filterText.toLowerCase())
  )

  return (
    <div>
      <div className="page-header">
        <h1>Compatibility Intelligence</h1>
        <p>Inspect technology compatibility records and query stack constraints.</p>
      </div>

      {error && (
        <div className="list-item" style={{ marginBottom: 14, borderColor: '#d9534f', color: '#a94442' }}>
          ⚠️ {error}
        </div>
      )}

      <form onSubmit={handleQuery} style={{ display: 'flex', gap: 10, marginBottom: 16 }}>
        <input
          className="input-field"
          placeholder="Ask Compatibility Intelligence (e.g., Is FastAPI compatible with Pydantic v2?)"
          value={aiQuery}
          onChange={(e) => setAiQuery(e.target.value)}
        />
        <button type="submit" className="btn-primary" disabled={querying}>
          {querying ? 'Checking...' : 'Check'}
        </button>
      </form>

      {aiResult && (
        <div className="card" style={{ marginBottom: 16 }}>
          <h3>Compatibility Report ({aiResult.status})</h3>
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
          placeholder="Filter by technology or version..."
          value={filterText}
          onChange={(e) => setFilterText(e.target.value)}
        />
      </div>

      <div className="card-grid">
        <div className="card">
          <h3>Records ({filtered.length})</h3>
          {loading ? (
            <p className="list-item">⏳ Loading...</p>
          ) : (
            <ul className="list-stack">
              {filtered.map((r) => (
                <li
                  key={r.compatibility_id}
                  className="list-item"
                  style={{
                    cursor: 'pointer',
                    borderColor: selected?.compatibility_id === r.compatibility_id ? '#8538db' : '#efe4ff',
                  }}
                  onClick={() => setSelected(r)}
                >
                  <strong>{r.technology_name || r.compatibility_id} ({r.version || 'N/A'})</strong>
                  {r.technology_type || 'technology'} • {r.filename || r.document_id}
                </li>
              ))}
              {filtered.length === 0 && (
                <li className="list-item">No compatibility records found.</li>
              )}
            </ul>
          )}
        </div>

        <div className="card">
          <h3>Compatibility Details</h3>
          {selected ? (
            <pre style={{ whiteSpace: 'pre-wrap', fontSize: 12, fontFamily: 'inherit' }}>
              {selected.text}
            </pre>
          ) : (
            <p className="list-item">Select a record to view details.</p>
          )}
        </div>
      </div>
    </div>
  )
}
