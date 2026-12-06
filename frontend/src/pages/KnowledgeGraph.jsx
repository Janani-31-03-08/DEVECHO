import React, { useEffect, useState } from 'react'
import { dashboardApi } from '../api/services.js'

export default function KnowledgeGraph() {
  const [graph, setGraph] = useState({ nodes: [], edges: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    dashboardApi
      .getKnowledgeGraph()
      .then((data) => setGraph({ nodes: data?.nodes || [], edges: data?.edges || [] }))
      .catch((err) => setError(err.message || 'Failed to load knowledge graph.'))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div>
      <div className="page-header">
        <h1>Knowledge Graph</h1>
        <p>Nodes and relationships extracted from indexed documents.</p>
      </div>

      {error && (
        <div className="list-item" style={{ marginBottom: 14, borderColor: '#d9534f', color: '#a94442' }}>
          ⚠️ {error}
        </div>
      )}

      {loading ? (
        <div className="card">⏳ Loading knowledge graph...</div>
      ) : (
        <div className="card-grid">
          <div className="card">
            <h3>Nodes ({graph.nodes.length})</h3>
            <ul className="list-stack">
              {graph.nodes.map((n, idx) => (
                <li className="list-item" key={n.id || idx}>
                  <strong>{n.label || n.name || n.id}</strong>
                  Type: {n.type || n.category || 'node'}
                </li>
              ))}
              {graph.nodes.length === 0 && (
                <li className="list-item">No knowledge nodes available yet.</li>
              )}
            </ul>
          </div>

          <div className="card">
            <h3>Relationships ({graph.edges.length})</h3>
            <ul className="list-stack">
              {graph.edges.map((e, idx) => (
                <li className="list-item" key={idx}>
                  <strong>{e.source} → {e.target}</strong>
                  {e.label || e.relation || 'related_to'}
                </li>
              ))}
              {graph.edges.length === 0 && (
                <li className="list-item">No relationships recorded yet.</li>
              )}
            </ul>
          </div>
        </div>
      )}
    </div>
  )
}
