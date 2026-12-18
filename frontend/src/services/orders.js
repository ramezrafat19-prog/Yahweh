import { apiRequest } from './api.js'

export function createOrder(order, { token, signal } = {}) {
  return apiRequest('/orders/', {
    method: 'POST',
    body: order,
    token,
    signal,
  })
}

export function fetchOrders({ token, signal } = {}) {
  return apiRequest('/orders/', { token, signal })
}

export function fetchOrder(orderId, { token, signal } = {}) {
  return apiRequest(`/orders/${orderId}`, { token, signal })
}
