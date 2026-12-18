import { apiRequest } from './api.js'

export function fetchAddresses({ token, signal } = {}) {
  return apiRequest('/addresses/', { token, signal })
}

export function createAddress(address, { token, signal } = {}) {
  return apiRequest('/addresses/', {
    method: 'POST',
    body: address,
    token,
    signal,
  })
}
