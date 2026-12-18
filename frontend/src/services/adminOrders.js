import { apiRequest } from './api.js'

export function fetchAdminOrders({ token, signal } = {}) {
  return apiRequest('/admin/orders/', { token, signal })
}

export function updateAdminOrderStatus(orderId, newStatus, { token, signal } = {}) {
  return apiRequest(`/admin/orders/${orderId}/status`, {
    method: 'PATCH',
    body: { status: newStatus },
    token,
    signal,
  })
}
