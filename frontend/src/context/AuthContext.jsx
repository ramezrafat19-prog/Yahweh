import { useCallback, useEffect, useState } from 'react'
import PropTypes from 'prop-types'
import { loginRequest } from '../services/auth.js'
import { apiRequest } from '../services/api.js'
import { AuthContext } from './authContext.js'
const TOKEN_STORAGE_KEY = 'yahweh_access_token'
const VALID_ROLES = new Set(['customer', 'admin'])

function getTokenExpiration(token) {
  try {
    const encodedPayload = token.split('.')[1]
    const base64Payload = encodedPayload.replace(/-/g, '+').replace(/_/g, '/')
    const payload = JSON.parse(window.atob(base64Payload))
    return typeof payload.exp === 'number' ? payload.exp * 1000 : 0
  } catch {
    return 0
  }
}

function getStoredToken() {
  const token = window.sessionStorage.getItem(TOKEN_STORAGE_KEY)
  if (token && getTokenExpiration(token) > Date.now()) {
    return token
  }
  window.sessionStorage.removeItem(TOKEN_STORAGE_KEY)
  return null
}

export function AuthProvider({ children }) {
  const [accessToken, setAccessToken] = useState(getStoredToken)
  const [role, setRole] = useState(null)
  const [roleStatus, setRoleStatus] = useState(accessToken ? 'loading' : 'unauthenticated')

  const logout = useCallback(() => {
    window.sessionStorage.removeItem(TOKEN_STORAGE_KEY)
    setAccessToken(null)
    setRole(null)
    setRoleStatus('unauthenticated')
  }, [])

  const login = useCallback(async (email, password) => {
    const token = await loginRequest(email, password)
    const user = await apiRequest('/users/me', { token })
    if (!VALID_ROLES.has(user?.role)) {
      throw new Error('The API returned an unexpected account role.')
    }
    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, token)
    setAccessToken(token)
    setRole(user.role)
    setRoleStatus('loaded')
  }, [])

  useEffect(() => {
    if (!accessToken) {
      setRole(null)
      setRoleStatus('unauthenticated')
      return undefined
    }

    const controller = new AbortController()
    setRoleStatus('loading')

    apiRequest('/users/me', {
      token: accessToken,
      signal: controller.signal,
    }).then((user) => {
      if (!controller.signal.aborted) {
        if (!VALID_ROLES.has(user?.role)) {
          throw new Error('The API returned an unexpected account role.')
        }
        setRole(user.role)
        setRoleStatus('loaded')
      }
    }).catch((error) => {
      if (!controller.signal.aborted) {
        setRole(null)
        setRoleStatus('error')
        if (error.message !== 'The API returned an unexpected account role.') {
          logout()
        }
      }
    })

    return () => controller.abort()
  }, [accessToken, logout])

  useEffect(() => {
    if (!accessToken) {
      return undefined
    }

    const expiration = getTokenExpiration(accessToken)
    const timer = window.setTimeout(
      logout,
      Math.max(expiration - Date.now(), 0),
    )
    return () => window.clearTimeout(timer)
  }, [accessToken, logout])

  useEffect(() => {
    window.addEventListener('yahweh:auth-expired', logout)
    return () => window.removeEventListener('yahweh:auth-expired', logout)
  }, [logout])

  return (
    <AuthContext.Provider value={{
      accessToken,
      isAuthenticated: Boolean(accessToken),
      role,
      roleStatus,
      login,
      logout,
    }}>
      {children}
    </AuthContext.Provider>
  )
}

AuthProvider.propTypes = {
  children: PropTypes.node.isRequired,
}
