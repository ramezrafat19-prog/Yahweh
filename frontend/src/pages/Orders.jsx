import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/useAuth.js'
import { apiRequest } from '../services/api.js'
import { fetchOrder, fetchOrders } from '../services/orders.js'
import { fetchPayments } from '../services/payments.js'
import '../styles/orders.css'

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
    : date.toLocaleString(undefined, {
        dateStyle: 'medium',
        timeStyle: 'short',
      })
}

function Orders() {
  const { accessToken } = useAuth()
  const [orders, setOrders] = useState([])
  const [payments, setPayments] = useState([])
  const [menuItems, setMenuItems] = useState([])
  const [status, setStatus] = useState('loading')
  const [error, setError] = useState('')
  const [paymentWarning, setPaymentWarning] = useState('')
  const [expandedOrderId, setExpandedOrderId] = useState(null)
  const [details, setDetails] = useState({})
  const [detailsLoadingId, setDetailsLoadingId] = useState(null)
  const [detailsError, setDetailsError] = useState('')

  useEffect(() => {
    if (!accessToken) {
      return undefined
    }

    const controller = new AbortController()

    async function loadOrders() {
      setStatus('loading')
      setError('')
      setPaymentWarning('')

      try {
        const [orderResponse, menuResponse] = await Promise.all([
          fetchOrders({ token: accessToken, signal: controller.signal }),
          apiRequest('/menu-items/', { signal: controller.signal }),
        ])
        if (!Array.isArray(orderResponse)) {
          throw new Error('The API returned an invalid order list.')
        }
        if (!Array.isArray(menuResponse)) {
          throw new Error('The API returned an invalid menu list.')
        }

        setOrders(orderResponse)
        setMenuItems(menuResponse)

        try {
          const paymentResponse = await fetchPayments({
            token: accessToken,
            signal: controller.signal,
          })
          if (!Array.isArray(paymentResponse)) {
            throw new Error('The API returned an invalid payment list.')
          }
          setPayments(paymentResponse)
        } catch (paymentError) {
          if (!controller.signal.aborted) {
            setPayments([])
            setPaymentWarning(
              paymentError instanceof Error
                ? `Payment information could not be loaded: ${paymentError.message}`
                : 'Payment information could not be loaded.',
            )
          }
        }

        setStatus('success')
      } catch (requestError) {
        if (!controller.signal.aborted) {
          setError(requestError instanceof Error ? requestError.message : 'Could not load your orders.')
          setStatus('error')
        }
      }
    }

    loadOrders()
    return () => controller.abort()
  }, [accessToken])

  const menuNamesById = useMemo(
    () => new Map(menuItems
      .filter((item) => Number.isSafeInteger(item?.id))
      .map((item) => [item.id, item.name])),
    [menuItems],
  )

  const paymentsByOrderId = useMemo(
    () => new Map(payments.map((payment) => [payment.order_id, payment])),
    [payments],
  )

  async function toggleDetails(orderId) {
    if (expandedOrderId === orderId) {
      setExpandedOrderId(null)
      return
    }

    setExpandedOrderId(orderId)
    setDetailsError('')
    if (details[orderId]) {
      return
    }

    setDetailsLoadingId(orderId)
    try {
      const order = await fetchOrder(orderId, { token: accessToken })
      setDetails((current) => ({ ...current, [orderId]: order }))
    } catch (requestError) {
      setDetailsError(
        requestError instanceof Error
          ? requestError.message
          : 'Could not load order details.',
      )
    } finally {
      setDetailsLoadingId(null)
    }
  }

  if (status === 'loading') {
    return (
      <section className="orders-page">
        <p role="status">Loading your orders...</p>
      </section>
    )
  }

  if (status === 'error') {
    return (
      <section className="orders-page">
        <header className="orders-header">
          <p className="eyebrow">Account</p>
          <h1>My Orders</h1>
        </header>
        <p className="orders-error" role="alert">{error}</p>
      </section>
    )
  }

  return (
    <section className="orders-page" aria-labelledby="orders-title">
      <header className="orders-header">
        <p className="eyebrow">Account</p>
        <h1 id="orders-title">My Orders</h1>
      </header>

      {paymentWarning && (
        <p className="orders-warning" role="status">{paymentWarning}</p>
      )}
      {detailsError && (
        <p className="orders-error" role="alert">{detailsError}</p>
      )}

      {orders.length === 0 ? (
        <section className="orders-empty">
          <h2>No orders yet</h2>
          <p>Your completed checkout orders will appear here.</p>
          <Link className="button button-primary" to="/menu">Browse the Menu</Link>
        </section>
      ) : (
        <div className="orders-list">
          {orders.map((order) => {
            const payment = paymentsByOrderId.get(order.id)
            const expanded = expandedOrderId === order.id
            const displayedOrder = details[order.id] || order

            return (
              <article className="order-card" key={order.id}>
                <div className="order-card-header">
                  <div>
                    <p className="order-id">Order #{order.id}</p>
                    <p className="order-date">{formatDate(order.created_at)}</p>
                  </div>
                  <p className="order-status">{order.status}</p>
                </div>

                <div className="order-summary">
                  <dl>
                    <div><dt>Subtotal</dt><dd>{formatCurrency(order.subtotal)}</dd></div>
                    <div><dt>Delivery fee</dt><dd>{formatCurrency(order.delivery_fee)}</dd></div>
                    <div className="order-total"><dt>Total</dt><dd>{formatCurrency(order.total)}</dd></div>
                  </dl>
                  {payment && (
                    <dl className="order-payment">
                      <div><dt>Payment method</dt><dd>{payment.method}</dd></div>
                      <div><dt>Payment status</dt><dd>{payment.status}</dd></div>
                    </dl>
                  )}
                </div>

                <button
                  className="order-details-button"
                  type="button"
                  aria-expanded={expanded}
                  onClick={() => toggleDetails(order.id)}
                >
                  {expanded ? 'Hide details' : 'View details'}
                </button>

                {expanded && (
                  <div className="order-details">
                    {detailsLoadingId === order.id ? (
                      <p role="status">Loading details...</p>
                    ) : (
                      <ul>
                        {(displayedOrder.items || []).map((item) => (
                          <li key={item.id}>
                            <span>
                              {menuNamesById.get(item.menu_item_id)
                                || `Menu item #${item.menu_item_id}`}
                            </span>
                            <span>Quantity: {item.quantity}</span>
                            <strong>{formatCurrency(item.unit_price)}</strong>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </article>
            )
          })}
        </div>
      )}
    </section>
  )
}

export default Orders
