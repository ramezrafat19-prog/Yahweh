const API_PREFIX = '/api/v1'
const apiBaseUrl = import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '')

function getErrorMessage(detail, status) {
  if (typeof detail === 'string') {
    return detail
  }

  if (Array.isArray(detail)) {
    return detail
      .map((issue) => {
        const field = Array.isArray(issue.loc) ? issue.loc.slice(1).join('.') : ''
        return field ? `${field}: ${issue.msg}` : issue.msg
      })
      .filter(Boolean)
      .join(' ')
  }

  return `Request failed with status ${status}. Please try again.`
}

export async function apiRequest(path, { method = 'GET', body, token, signal } = {}) {
  if (import.meta.env.DEV && !apiBaseUrl) {
    throw new Error(
      'API is not configured for development. Set VITE_API_BASE_URL to the backend origin and restart Vite.',
    )
  }
  if (import.meta.env.PROD && !apiBaseUrl) {
    throw new Error(
      'API is not configured for production. Set VITE_API_BASE_URL to the backend origin.',
    )
  }

  const headers = { Accept: 'application/json' }
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  let response
  try {
    const requestOrigin = import.meta.env.PROD ? apiBaseUrl : ''
    response = await fetch(`${requestOrigin}${API_PREFIX}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    })
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        'Could not reach the API. Check the backend service and VITE_API_BASE_URL configuration.',
      )
    }
    throw error
  }

  const responseText = await response.text()
  let data = null
  if (responseText) {
    try {
      data = JSON.parse(responseText)
    } catch {
      if (response.ok) {
        throw new Error('The API returned an invalid response. Please try again later.')
      }
    }
  }

  if (!response.ok) {
    if (response.status === 401 && token) {
      window.dispatchEvent(new Event('yahweh:auth-expired'))
    }
    if (responseText && data === null) {
      throw new Error(`The API returned an unexpected response (${response.status}).`)
    }
    throw new Error(getErrorMessage(data?.detail, response.status))
  }

  return data
}
