import React, { useEffect, useState } from 'react'
import { API_BASE_URL } from '../api/client.js'
import { healthApi } from '../api/services.js'

export default function Settings() {
  const [health, setHealth] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const checkHealth = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await healthApi.check()
      setHealth(res)
    } catch (err) {
      setHealth(null)
      setError(err.message || 'Backend unreachable.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    checkHealth()
  }, [])

  return (
    <div>
      <div className="page-header">
        <h1>Settings &amp; Diagnostics</h1>
        <p>Live FastAPI backend, AI Engine, and storage connection status.</p>
      </div>

      <div className="card">
        <h3>System Status</h3>
        <ul className="list-stack">
          <li className="list-item">
            <strong>Backend API Base URL</strong>
            {API_BASE_URL}
          </li>
          <li className="list-item">
            <strong>Backend Connection</strong>
            {loading
              ? '⏳ Checking...'
              : health
              ? `✅ Connected (${health.app} v${health.version})`
              : `❌ Disconnected (${error})`}
          </li>
          <li className="list-item">
            <strong>Adaption AI Configuration</strong>
            {health
              ? health.adaption_configured
                ? '✅ ADAPTION_API_KEY configured'
                : '⚠️ ADAPTION_API_KEY not configured (using safe deterministic fallback)'
              : 'Unknown (backend offline)'}
          </li>
        </ul>
        <div style={{ marginTop: 14 }}>
          <button className="btn-primary" onClick={checkHealth}>
            Refresh Status
          </button>
        </div>
      </div>
    </div>
  )
}
