import { apiRequest } from './api.js'

export async function loginRequest(email, password) {
  const data = await apiRequest('/auth/token', {
    method: 'POST',
    body: { email, password },
  })

  if (
    typeof data?.access_token !== 'string'
    || data.token_type?.toLowerCase() !== 'bearer'
  ) {
    throw new Error('The API returned an unexpected login response.')
  }

  return data.access_token
}

export function registerRequest({ full_name, email, password }) {
  return apiRequest('/users/', {
    method: 'POST',
    body: { full_name, email, password },
  })
}
