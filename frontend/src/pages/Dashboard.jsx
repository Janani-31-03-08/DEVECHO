import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  compatibilityApi,
  dashboardApi,
  decisionMemoryApi,
  intelligenceApi,
} from '../api/services.js'

export default function Dashboard() {
  const navigate = useNavigate()
  const [stats, setStats] = useState(null)
  const [decisionsCount, setDecisionsCount] = useState(0)
  const [compatCount, setCompatCount] = useState(0)
  const [alerts, setAlerts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadDashboard = async () => {
    setLoading(true)
    setError('')
    try {
      const [statsRes, decisionsRes, compatRes, alertsRes] = await Promise.all([
        dashboardApi.getStats(),
        decisionMemoryApi.list().catch(() => []),
        compatibilityApi.list().catch(() => []),
        intelligenceApi.getAlerts(true).catch(() => []),
      ])
      setStats(statsRes)
      setDecisionsCount(Array.isArray(decisionsRes) ? decisionsRes.length : 0)
      setCompatCount(Array.isArray(compatRes) ? compatRes.length : 0)
      setAlerts(Array.isArray(alertsRes) ? alertsRes.slice(0, 4) : [])
    } catch (err) {
      setError(err.message || 'Failed to load dashboard from backend.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDashboard()
  }, [])

  return (
    <div>
      <div className="page-header">
        <h1>DEV-ECHO Engineering Memory</h1>
        <p>Live overview of indexed documents, decisions, compatibility, and alerts.</p>
      </div>

      {error && (
        <div className="list-item" style={{ marginBottom: 16, borderColor: '#d9534f', color: '#a94442' }}>
          ⚠️ {error}{' '}
          <button className="btn-primary" style={{ marginLeft: 10, padding: '4px 10px' }} onClick={loadDashboard}>
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <div className="card">⏳ Loading dashboard metrics from FastAPI...</div>
      ) : (
        <>
          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-label">Total Documents</div>
              <div className="stat-value">{stats?.total_documents ?? 0}</div>
              <div className="stat-sub">Uploaded to backend</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Knowledge Units</div>
              <div className="stat-value">{stats?.total_knowledge_units ?? 0}</div>
              <div className="stat-sub">Indexed in SQLite + ChromaDB</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Engineering Decisions</div>
              <div className="stat-value">{decisionsCount || stats?.total_decisions || 0}</div>
              <div className="stat-sub">Decision Memory</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Compatibility Records</div>
              <div className="stat-value">{compatCount}</div>
              <div className="stat-sub">Stack constraints</div>
            </div>
          </div>

          <div className="card-grid">
            <div className="card">
              <h3>Recent Intelligence Alerts ({alerts.length})</h3>
              <ul className="list-stack">
                {alerts.map((a) => (
                  <li className="list-item" key={a.id}>
                    <strong>[{a.severity || 'info'}] {a.title || a.alert_type}</strong>
                    {a.message || a.description}
                  </li>
                ))}
                {alerts.length === 0 && (
                  <li className="list-item">No unread intelligence alerts.</li>
                )}
              </ul>
            </div>

            <div className="card">
              <h3>Quick Access</h3>
              <div className="list-stack">
                <button className="btn-primary" onClick={() => navigate('/vault')}>
                  📁 Open Knowledge Vault
                </button>
                <button className="btn-primary" onClick={() => navigate('/chat')}>
                  💬 Chat with ECHO
                </button>
                <button className="btn-primary" onClick={() => navigate('/decision-memory')}>
                  🏛️ Decision Memory
                </button>
                <button className="btn-primary" onClick={() => navigate('/compatibility')}>
                  🧩 Compatibility Intelligence
                </button>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
