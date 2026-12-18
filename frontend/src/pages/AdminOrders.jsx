import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/useAuth.js'
import {
  fetchAdminOrders,
  updateAdminOrderStatus,
} from '../services/adminOrders.js'
import '../styles/admin-orders.css'

const TRANSITIONS = {
  pending: ['confirmed', 'cancelled'],
  confirmed: ['preparing', 'cancelled'],
  preparing: ['ready', 'cancelled'],
  ready: ['completed'],
  completed: [],
  cancelled: [],
}

const currencyFormatter = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
})

function formatCurrency(value) {
  const amount = Number(value)
  return currencyFormatter.format(Number.isFinite(amount) ? amount : 0)
}

function formatDate(value) {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

function AdminOrders() {
  const { accessToken } = useAuth()
  const [orders, setOrders] = useState([])
  const [status, setStatus] = useState('loading')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [updatingId, setUpdatingId] = useState(null)

  useEffect(() => {
    if (!accessToken) {
      return undefined
    }

    const controller = new AbortController()
    async function load() {
      setStatus('loading')
      setError('')
      try {
        const response = await fetchAdminOrders({
          token: accessToken,
          signal: controller.signal,
        })
        if (!Array.isArray(response)) {
          throw new Error('The API returned an invalid order list.')
        }
        setOrders(response)
        setStatus('success')
      } catch (requestError) {
        if (!controller.signal.aborted) {
          setError(requestError instanceof Error ? requestError.message : 'Could not load orders.')
          setStatus('error')
        }
      }
    }

    load()
    return () => controller.abort()
  }, [accessToken])

  async function handleStatusUpdate(orderId, newStatus) {
    setUpdatingId(orderId)
    setError('')
    setSuccess('')
    try {
      const updated = await updateAdminOrderStatus(orderId, newStatus, {
        token: accessToken,
      })
      setOrders((current) => current.map((order) => (
        order.id === updated.id ? updated : order
      )))
      setSuccess(`Order #${orderId} updated to ${updated.status}.`)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Could not update order.')
    } finally {
      setUpdatingId(null)
    }
  }

  return (
    <section className="admin-orders-page" aria-labelledby="admin-orders-title">
      <header className="admin-orders-header">
        <div>
          <p className="eyebrow">Administration</p>
          <h1 id="admin-orders-title">Orders</h1>
        </div>
        <Link className="button button-secondary" to="/admin">Back to dashboard</Link>
      </header>

      {status === 'loading' && <p role="status">Loading orders...</p>}
      {status === 'error' && <p className="admin-orders-error" role="alert">{error}</p>}
      {success && <p className="admin-orders-success" role="status">{success}</p>}
      {status === 'success' && orders.length === 0 && (
        <section className="admin-orders-empty">
          <h2>No orders</h2>
          <p>No customer orders are available.</p>
        </section>
      )}

      {status === 'success' && orders.length > 0 && (
        <div className="admin-orders-list">
          {orders.map((order) => (
            <article className="admin-order-card" key={order.id}>
              <div className="admin-order-heading">
                <div>
                  <p className="admin-order-id">Order #{order.id}</p>
                  <p className="admin-order-date">{formatDate(order.created_at)}</p>
                </div>
                <strong className="admin-order-status">{order.status}</strong>
              </div>

              <dl className="admin-order-meta">
                <div>
                  <dt>Customer</dt>
                  <dd>{order.customer?.full_name || `User #${order.user_id}`}</dd>
                </div>
                <div>
                  <dt>Email</dt>
                  <dd>{order.customer?.email || 'Unavailable'}</dd>
                </div>
                <div>
                  <dt>Total</dt>
                  <dd>{formatCurrency(order.total)}</dd>
                </div>
              </dl>

              <div className="admin-order-items">
                <h2>Items</h2>
                <ul>
                  {(order.items || []).map((item) => (
                    <li key={item.id}>
                      <span>Menu item #{item.menu_item_id}</span>
                      <span>Quantity: {item.quantity}</span>
                      <strong>{formatCurrency(item.unit_price)}</strong>
                    </li>
                  ))}
                </ul>
              </div>

              {TRANSITIONS[order.status]?.length > 0 && (
                <div className="admin-order-actions">
                  {TRANSITIONS[order.status].map((nextStatus) => (
                    <button
                      type="button"
                      className="button button-secondary"
                      disabled={updatingId === order.id}
                      onClick={() => handleStatusUpdate(order.id, nextStatus)}
                      key={nextStatus}
                    >
                      {updatingId === order.id ? 'Updating...' : `Set ${nextStatus}`}
                    </button>
                  ))}
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  )
}

export default AdminOrders
