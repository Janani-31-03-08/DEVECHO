import React, { useEffect, useState } from 'react'
import { documentsApi, intelligenceApi } from '../api/services.js'

const TABS = [
  'Conflict Detection',
  'Knowledge Freshness',
  'Forgotten Knowledge',
  'Knowledge Gap Detection',
  'Intelligence Alerts',
]

function formatItem(tab, item, idx, docsById = {}) {
  if (tab === 'Conflict Detection') {
    return {
      title: item.topic || `Conflict #${item.id || idx + 1}`,
      badge: [item.severity, item.status].filter(Boolean).join(' • '),
      detail: item.description || item.summary || 'Contradictory knowledge detected.',
    }
  }
  if (tab === 'Knowledge Freshness') {
    const docName = docsById[item.document_id] || item.document_name || `Document #${item.document_id || idx + 1}`
    const checkedDate = item.last_checked_at
      ? new Date(item.last_checked_at).toLocaleDateString()
      : 'Date unavailable'
    return {
      title: docName,
      badge: [item.status, item.age_days != null ? `${item.age_days}d old` : null]
        .filter(Boolean)
        .join(' • '),
      detail: item.reason || `Last checked: ${checkedDate}`,
    }
  }
  if (tab === 'Forgotten Knowledge') {
    const docName =
      docsById[item.document_id] ||
      item.connected_topic ||
      `Document #${item.document_id || idx + 1}`
    return {
      title: docName,
      badge: [
        item.status,
        item.connected_topic,
        item.relevance_score != null ? `score ${Number(item.relevance_score).toFixed(2)}` : null,
      ]
        .filter(Boolean)
        .join(' • '),
      detail:
        [item.recommendation, item.supporting_reference].filter(Boolean).join(' — ') ||
        'No recommendation available.',
    }
  }
  if (tab === 'Knowledge Gap Detection') {
    return {
      title: item.topic || item.title || `Gap #${item.id || idx + 1}`,
      badge: [item.severity, item.status].filter(Boolean).join(' • '),
      detail: item.gap_description || item.description || item.recommendation || 'Missing engineering documentation.',
    }
  }
  return {
    title: item.title || item.alert_type || `Alert #${item.id || idx + 1}`,
    badge: [item.severity, item.is_read ? 'Read' : 'Unread'].filter(Boolean).join(' • '),
    detail: item.message || item.description || 'Intelligence alert.',
  }
}

export default function IntelligenceCenter() {
  const [activeTab, setActiveTab] = useState(TABS[0])
  const [data, setData] = useState({
    'Conflict Detection': [],
    'Knowledge Freshness': [],
    'Forgotten Knowledge': [],
    'Knowledge Gap Detection': [],
    'Intelligence Alerts': [],
  })
  const [docsById, setDocsById] = useState({})
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')

  const loadAll = async () => {
    setLoading(true)
    setError('')
    try {
      const [conflicts, freshness, forgotten, gaps, alerts, docs] = await Promise.all([
        intelligenceApi.getConflicts(),
        intelligenceApi.getFreshness(),
        intelligenceApi.getForgotten(),
        intelligenceApi.getGaps(),
        intelligenceApi.getAlerts(false),
        documentsApi.list().catch(() => []),
      ])
      const docMap = {}
      if (Array.isArray(docs)) {
        docs.forEach((d) => {
          docMap[d.id] = d.filename
        })
      }
      setDocsById(docMap)
      setData({
        'Conflict Detection': Array.isArray(conflicts) ? conflicts : [],
        'Knowledge Freshness': Array.isArray(freshness) ? freshness : [],
        'Forgotten Knowledge': Array.isArray(forgotten) ? forgotten : [],
        'Knowledge Gap Detection': Array.isArray(gaps) ? gaps : [],
        'Intelligence Alerts': Array.isArray(alerts) ? alerts : [],
      })
    } catch (err) {
      setError(err.message || 'Failed to load intelligence data.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  const handleRunAll = async () => {
    setRunning(true)
    setError('')
    try {
      await intelligenceApi.runAll()
      await loadAll()
    } catch (err) {
      setError(err.message || 'Failed to run intelligence checks.')
    } finally {
      setRunning(false)
    }
  }

  const handleMarkRead = async (alertId) => {
    try {
      await intelligenceApi.markAlertRead(alertId)
      setData((prev) => ({
        ...prev,
        'Intelligence Alerts': prev['Intelligence Alerts'].map((a) =>
          a.id === alertId ? { ...a, is_read: true } : a
        ),
      }))
    } catch (err) {
      setError(err.message || 'Failed to mark alert as read.')
    }
  }

  const items = data[activeTab] || []

  return (
    <div>
      <div
        className="page-header"
        style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}
      >
        <div>
          <h1>Intelligence Center</h1>
          <p>Conflicts, freshness, forgotten knowledge, gaps, and alerts.</p>
        </div>
        <button className="btn-primary" disabled={running} onClick={handleRunAll}>
          {running ? 'Running...' : '⚡ Run All Checks'}
        </button>
      </div>

      {error && (
        <div className="list-item" style={{ marginBottom: 14, borderColor: '#d9534f', color: '#a94442' }}>
          ⚠️ {error}
        </div>
      )}

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 18 }}>
        {TABS.map((tab) => (
          <button
            key={tab}
            className="btn-primary"
            style={{ opacity: activeTab === tab ? 1 : 0.65 }}
            onClick={() => setActiveTab(tab)}
          >
            {tab} ({(data[tab] || []).length})
          </button>
        ))}
      </div>

      <div className="card">
        <h3>{activeTab}</h3>
        {loading ? (
          <p className="list-item">⏳ Loading intelligence records...</p>
        ) : (
          <ul className="list-stack">
            {items.map((item, idx) => {
              const formatted = formatItem(activeTab, item, idx, docsById)
              return (
                <li key={item.id || idx} className="list-item">
                  <strong>
                    {formatted.title}
                    {formatted.badge ? ` [${formatted.badge}]` : ''}
                  </strong>
                  <div>{formatted.detail}</div>
                  {activeTab === 'Intelligence Alerts' && !item.is_read && (
                    <div style={{ marginTop: 8 }}>
                      <button className="btn-primary" onClick={() => handleMarkRead(item.id)}>
                        Mark as Read
                      </button>
                    </div>
                  )}
                </li>
              )
            })}
            {items.length === 0 && (
              <li className="list-item">No records in {activeTab}.</li>
            )}
          </ul>
        )}
      </div>
    </div>
  )
}
