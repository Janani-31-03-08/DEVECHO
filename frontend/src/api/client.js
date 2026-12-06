export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

export async function apiRequest(path, options = {}) {
  const url = `${API_BASE_URL}${path}`
  const isFormData = options.body instanceof FormData
  const timeoutMs = options.timeoutMs ?? 75000

  const headers = isFormData
    ? options.headers || {}
    : {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      }

  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)

  let response
  try {
    response = await fetch(url, {
      ...options,
      headers,
      signal: controller.signal,
    })
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw new Error('Request timed out. Please check if the FastAPI backend is running.')
    }
    throw new Error(err?.message || 'Network error. Unable to reach the FastAPI backend.')
  } finally {
    clearTimeout(timer)
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`
    try {
      const errData = await response.json()
      if (errData?.detail) {
        detail =
          typeof errData.detail === 'string'
            ? errData.detail
            : JSON.stringify(errData.detail)
      }
    } catch {
      // Keep default status message
    }
    throw new Error(detail)
  }

  return response.json()
}
