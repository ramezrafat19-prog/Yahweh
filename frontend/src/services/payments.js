import { apiRequest } from './api.js'

export function createPayment(payment, { token, signal } = {}) {
  return apiRequest('/payments/', {
    method: 'POST',
    body: payment,
    token,
    signal,
  })
}

export function fetchPayments({ token, signal } = {}) {
  return apiRequest('/payments/', { token, signal })
}
