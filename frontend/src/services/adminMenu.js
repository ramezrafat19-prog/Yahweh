import { apiRequest } from './api.js'

export function fetchAdminMenuItems({ token, signal } = {}) {
  return apiRequest('/menu-items/', { token, signal })
}

export function fetchAdminCategories({ token, signal } = {}) {
  return apiRequest('/categories/', { token, signal })
}

export function createAdminMenuItem(item, { token, signal } = {}) {
  return apiRequest('/menu-items/', {
    method: 'POST',
    body: item,
    token,
    signal,
  })
}

export function updateAdminMenuItem(itemId, item, { token, signal } = {}) {
  return apiRequest(`/menu-items/${itemId}`, {
    method: 'PATCH',
    body: item,
    token,
    signal,
  })
}

export function deleteAdminMenuItem(itemId, { token, signal } = {}) {
  return apiRequest(`/menu-items/${itemId}`, {
    method: 'DELETE',
    token,
    signal,
  })
}
