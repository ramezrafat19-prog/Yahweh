import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/useAuth.js'
import { apiRequest } from '../services/api.js'
import '../styles/auth.css'

function Account() {
  const { accessToken } = useAuth()
  const [verification, setVerification] = useState({
    status: 'loading',
    message: '',
  })

  useEffect(() => {
    if (!accessToken) {
      setVerification({
        status: 'error',
        message: 'Your session is unavailable. Please log in again.',
      })
      return undefined
    }

    const controller = new AbortController()
    let isCurrent = true

    async function verifySession() {
      setVerification({ status: 'loading', message: '' })

      try {
        const users = await apiRequest('/users/', {
          token: accessToken,
          signal: controller.signal,
        })

        if (!Array.isArray(users)) {
          throw new Error('The API returned an unexpected account response.')
        }

        if (isCurrent) {
          setVerification({
            status: 'success',
            message: 'The backend confirmed your session is active.',
          })
        }
      } catch (error) {
        if (isCurrent && !controller.signal.aborted) {
          setVerification({
            status: 'error',
            message: error.message,
          })
        }
      }
    }

    verifySession()

    return () => {
      isCurrent = false
      controller.abort()
    }
  }, [accessToken])

  return (
    <section className="auth-page">
      <section className="auth-card account-card" aria-labelledby="account-title">
        <p className="eyebrow">Account access</p>
        <h1 id="account-title">You are signed in</h1>
        <p className="auth-intro">
          {verification.status === 'loading'
            ? 'Checking your session with Yahweh...'
            : verification.message}
        </p>
        {verification.status === 'loading' && (
          <p className="auth-status" role="status" aria-live="polite">
            Verifying your account...
          </p>
        )}
        {verification.status === 'success' && (
          <p className="auth-success" role="status" aria-live="polite">
            Backend session verified.
          </p>
        )}
        {verification.status === 'error' && (
          <p className="auth-error" role="alert">
            {verification.message}
          </p>
        )}
        <div className="account-actions">
          <Link className="button button-primary auth-submit" to="/orders">
            My Orders
          </Link>
          <Link className="button button-primary auth-submit" to="/menu">
            Explore the menu
          </Link>
        </div>
      </section>
    </section>
  )
}

export default Account
