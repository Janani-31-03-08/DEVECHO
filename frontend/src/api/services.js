import { apiRequest } from './client.js'

export const healthApi = {
  check: () => apiRequest('/health'),
}

export const dashboardApi = {
  getStats: () => apiRequest('/api/dashboard/stats', { timeoutMs: 10000 }),
  getKnowledgeGraph: () => apiRequest('/api/dashboard/knowledge-graph'),
  getDecisionTimeline: () => apiRequest('/api/dashboard/decision-timeline'),
}

export const documentsApi = {
  list: () => apiRequest('/api/documents'),
  get: (id) => apiRequest(`/api/documents/${id}`),
  upload: (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return apiRequest('/api/documents/upload', {
      method: 'POST',
      body: formData,
    })
  },
  remove: (id) =>
    apiRequest(`/api/documents/${id}`, {
      method: 'DELETE',
    }),
}

export const knowledgeApi = {
  list: () => apiRequest('/api/knowledge'),
  search: (q, topK = 5) =>
    apiRequest(`/api/knowledge/search?q=${encodeURIComponent(q)}&top_k=${topK}`),
}

export const intelligenceApi = {
  runAll: () => apiRequest('/api/intelligence/run-all', { method: 'POST' }),
  qa: (question, sessionId = 'default', topK = 5) =>
    apiRequest('/api/intelligence/qa', {
      method: 'POST',
      body: JSON.stringify({ question, session_id: sessionId, top_k: topK }),
    }),
  getConflicts: () => apiRequest('/api/intelligence/conflicts'),
  getFreshness: () => apiRequest('/api/intelligence/freshness'),
  getForgotten: () => apiRequest('/api/intelligence/forgotten'),
  getGaps: () => apiRequest('/api/intelligence/gaps'),
  getAlerts: (unreadOnly = false) =>
    apiRequest(`/api/intelligence/alerts?unread_only=${unreadOnly}`),
  markAlertRead: (alertId) =>
    apiRequest(`/api/intelligence/alerts/${alertId}/read`, { method: 'PATCH' }),
}

export const decisionMemoryApi = {
  list: () => apiRequest('/api/intelligence/decisions'),
  get: (decisionId) =>
    apiRequest(`/api/intelligence/decisions/${encodeURIComponent(decisionId)}`),
  query: (query, topK = 5) =>
    apiRequest('/api/intelligence/decisions/query', {
      method: 'POST',
      body: JSON.stringify({ query, top_k: topK }),
    }),
}

export const compatibilityApi = {
  list: () => apiRequest('/api/intelligence/compatibility'),
  get: (compatId) =>
    apiRequest(
      `/api/intelligence/compatibility/${encodeURIComponent(compatId)}`
    ),
  query: (query, topK = 5) =>
    apiRequest('/api/intelligence/compatibility/query', {
      method: 'POST',
      body: JSON.stringify({ query, top_k: topK }),
    }),
}
