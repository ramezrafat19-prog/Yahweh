import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/useAuth.js'
import { useCart } from '../context/useCart.js'
import { apiRequest } from '../services/api.js'
import { createAddress, fetchAddresses } from '../services/addresses.js'
import { createOrder } from '../services/orders.js'
import { createPayment } from '../services/payments.js'
import '../styles/checkout.css'

const PENDING_CHECKOUT_KEY = 'yahweh_pending_checkout'

const currencyFormatter = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
})

function formatCurrency(value) {
  const numericValue = Number(value)
  return currencyFormatter.format(Number.isFinite(numericValue) ? numericValue : 0)
}

function Checkout() {
  const { accessToken } = useAuth()
  const {
    cartItems,
    unresolvedCartItems,
    catalogStatus,
    clearCart,
  } = useCart()

  const [addresses, setAddresses] = useState([])
  const [selectedAddressId, setSelectedAddressId] = useState('')
  const [currentUserId, setCurrentUserId] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [loadingCheckoutData, setLoadingCheckoutData] = useState(true)
  const [showAddressForm, setShowAddressForm] = useState(false)
  const [addressForm, setAddressForm] = useState({
    label: '',
    city: '',
    street: '',
    building: '',
    details: '',
    is_default: false,
  })
  const [addressBusy, setAddressBusy] = useState(false)
  const [notes, setNotes] = useState('')
  const [method, setMethod] = useState('cash_on_delivery')
  const [createdOrder, setCreatedOrder] = useState(null)
  const [createdPayment, setCreatedPayment] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const cartSignature = useMemo(
    () => JSON.stringify(cartItems
      .map((item) => [item.id, item.quantity])
      .sort((a, b) => a[0] - b[0])),
    [cartItems],
  )

  useEffect(() => {
    if (!accessToken) {
      return undefined
    }

    const controller = new AbortController()

    async function loadCheckoutData() {
      setLoadingCheckoutData(true)
      setLoadError('')
      try {
        const [users, existingAddresses] = await Promise.all([
          apiRequest('/users/', { token: accessToken, signal: controller.signal }),
          fetchAddresses({ token: accessToken, signal: controller.signal }),
        ])

        if (
          !Array.isArray(users)
          || users.length !== 1
          || !Number.isSafeInteger(users[0]?.id)
          || users[0].id <= 0
        ) {
          throw new Error('Could not verify the current authenticated user.')
        }
        if (!Array.isArray(existingAddresses)) {
          throw new Error('The API returned an invalid address list.')
        }

        setCurrentUserId(users[0].id)
        setAddresses(existingAddresses)
        const defaultAddress = existingAddresses.find((address) => address.is_default)
          || existingAddresses[0]
        setSelectedAddressId(defaultAddress ? String(defaultAddress.id) : '')
      } catch (requestError) {
        if (!controller.signal.aborted) {
          setLoadError(requestError.message)
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoadingCheckoutData(false)
        }
      }
    }

    loadCheckoutData()
    return () => controller.abort()
  }, [accessToken])

  useEffect(() => {
    if (catalogStatus !== 'success' || !currentUserId) {
      return
    }

    try {
      const savedPending = JSON.parse(
        window.sessionStorage.getItem(PENDING_CHECKOUT_KEY),
      )
      if (
        savedPending
        && savedPending.signature === cartSignature
        && savedPending.userId === currentUserId
        && Number.isSafeInteger(savedPending.order?.id)
      ) {
        setCreatedOrder(savedPending.order)
      } else if (savedPending) {
        window.sessionStorage.removeItem(PENDING_CHECKOUT_KEY)
      }
    } catch {
      window.sessionStorage.removeItem(PENDING_CHECKOUT_KEY)
    }
  }, [catalogStatus, cartSignature, currentUserId])

  const invalidCartItems = useMemo(() => cartItems.filter((item) => (
    !Number.isSafeInteger(item.id)
    || item.id <= 0
    || !Number.isSafeInteger(item.quantity)
    || item.quantity <= 0
    || !item.is_available
  )), [cartItems])

  const orderItems = useMemo(() => {
    const quantities = new Map()
    cartItems.forEach((item) => {
      if (
        Number.isSafeInteger(item.id)
        && item.id > 0
        && Number.isSafeInteger(item.quantity)
        && item.quantity > 0
        && item.is_available
      ) {
        quantities.set(item.id, (quantities.get(item.id) || 0) + item.quantity)
      }
    })
    return Array.from(quantities, ([menu_item_id, quantity]) => ({
      menu_item_id,
      quantity,
    }))
  }, [cartItems])

  const cartBlocksCheckout = (
    cartItems.length === 0
    || invalidCartItems.length > 0
    || unresolvedCartItems.length > 0
  )

  async function handleAddressCreate(event) {
    event.preventDefault()
    setError('')

    if (!currentUserId) {
      setError('The authenticated user could not be verified.')
      return
    }

    setAddressBusy(true)
    try {
      const address = await createAddress({
        user_id: currentUserId,
        label: addressForm.label,
        city: addressForm.city,
        street: addressForm.street,
        building: addressForm.building || null,
        details: addressForm.details || null,
        is_default: addressForm.is_default,
      }, { token: accessToken })

      setAddresses((current) => [...current, address])
      setSelectedAddressId(String(address.id))
      setShowAddressForm(false)
      setAddressForm({
        label: '',
        city: '',
        street: '',
        building: '',
        details: '',
        is_default: false,
      })
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setAddressBusy(false)
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (busy || createdPayment) {
      return
    }
    if (cartBlocksCheckout) {
      setError('Resolve unavailable or unmatched cart items before checkout.')
      return
    }
    if (orderItems.length === 0) {
      setError('Your cart must contain at least one valid menu item.')
      return
    }

    setBusy(true)
    setError('')

    try {
      let order = createdOrder
      if (!order) {
        order = await createOrder({
          address_id: selectedAddressId ? Number(selectedAddressId) : null,
          notes: notes.trim() || null,
          items: orderItems,
        }, { token: accessToken })

        if (!Number.isSafeInteger(order?.id) || order.id <= 0) {
          throw new Error('The API returned an invalid order response.')
        }

        setCreatedOrder(order)
        window.sessionStorage.setItem(PENDING_CHECKOUT_KEY, JSON.stringify({
          signature: cartSignature,
          userId: currentUserId,
          order,
        }))
      }

      const payment = await createPayment({
        order_id: order.id,
        method,
      }, { token: accessToken })

      if (!Number.isSafeInteger(payment?.id) || payment.id <= 0) {
        throw new Error('The API returned an invalid payment response.')
      }

      setCreatedPayment(payment)
      window.sessionStorage.removeItem(PENDING_CHECKOUT_KEY)
      clearCart()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  if (loadingCheckoutData) {
    return (
      <section className="checkout-page">
        <p role="status">Loading checkout...</p>
      </section>
    )
  }

  return (
    <section className="checkout-page" aria-labelledby="checkout-title">
      <header className="checkout-header">
        <p className="eyebrow">Final step</p>
        <h1 id="checkout-title">Checkout</h1>
      </header>

      {loadError && (
        <p className="checkout-error" role="alert">{loadError}</p>
      )}
      {error && (
        <p className="checkout-error" role="alert">{error}</p>
      )}

      {createdPayment ? (
        <section className="checkout-confirmation" aria-labelledby="confirmation-title">
          <p className="eyebrow">Confirmed</p>
          <h2 id="confirmation-title">Order and payment created</h2>
          <dl>
            <div><dt>Order ID</dt><dd>{createdOrder.id}</dd></div>
            <div><dt>Payment ID</dt><dd>{createdPayment.id}</dd></div>
            <div><dt>Confirmed total</dt><dd>{formatCurrency(createdOrder.total)}</dd></div>
            <div>
              <dt>Payment status</dt>
              <dd>{createdPayment.status === 'pending' ? 'Pending' : createdPayment.status}</dd>
            </div>
          </dl>
          <p>Cash on delivery is pending; no real card or payment-gateway transaction occurred.</p>
          <Link className="button button-primary" to="/menu">Back to Menu</Link>
        </section>
      ) : (
        <form className="checkout-layout" onSubmit={handleSubmit}>
          <div className="checkout-main">
            <section className="checkout-card" aria-labelledby="items-title">
              <h2 id="items-title">Cart items</h2>
              {cartItems.length === 0 ? (
                <p>Your cart is empty. <Link to="/cart">Return to cart</Link>.</p>
              ) : (
                <ul className="checkout-items">
                  {cartItems.map((item) => (
                    <li key={item.cart_key}>
                      <span>{item.name} × {item.quantity}</span>
                      <strong>{formatCurrency(item.lineTotalCents / 100)}</strong>
                    </li>
                  ))}
                </ul>
              )}
              {(invalidCartItems.length > 0 || unresolvedCartItems.length > 0) && (
                <p className="checkout-warning">
                  Remove unavailable or unmatched items from the cart before checkout.
                </p>
              )}
            </section>

            <section className="checkout-card" aria-labelledby="address-title">
              <h2 id="address-title">Delivery address</h2>
              {addresses.length > 0 ? (
                <div className="address-options">
                  <label>
                    <input
                      type="radio"
                      name="address"
                      value=""
                      checked={selectedAddressId === ''}
                      onChange={() => setSelectedAddressId('')}
                    />
                    No address
                  </label>
                  {addresses.map((address) => (
                    <label key={address.id}>
                      <input
                        type="radio"
                        name="address"
                        value={address.id}
                        checked={selectedAddressId === String(address.id)}
                        onChange={() => setSelectedAddressId(String(address.id))}
                      />
                      {address.label}: {address.street}, {address.city}
                    </label>
                  ))}
                </div>
              ) : (
                <p>No saved addresses.</p>
              )}
              <button
                className="checkout-text-button"
                type="button"
                onClick={() => setShowAddressForm((visible) => !visible)}
              >
                {showAddressForm ? 'Cancel new address' : 'Create new address'}
              </button>

              {showAddressForm && (
                <div className="address-form">
                  <label>Label<input required value={addressForm.label} onChange={(event) => setAddressForm((form) => ({ ...form, label: event.target.value }))} /></label>
                  <label>City<input required value={addressForm.city} onChange={(event) => setAddressForm((form) => ({ ...form, city: event.target.value }))} /></label>
                  <label>Street<input required value={addressForm.street} onChange={(event) => setAddressForm((form) => ({ ...form, street: event.target.value }))} /></label>
                  <label>Building<input value={addressForm.building} onChange={(event) => setAddressForm((form) => ({ ...form, building: event.target.value }))} /></label>
                  <label>Details<input value={addressForm.details} onChange={(event) => setAddressForm((form) => ({ ...form, details: event.target.value }))} /></label>
                  <label className="address-default"><input type="checkbox" checked={addressForm.is_default} onChange={(event) => setAddressForm((form) => ({ ...form, is_default: event.target.checked }))} /> Default address</label>
                  <button className="button button-secondary" type="button" disabled={addressBusy} onClick={handleAddressCreate}>
                    {addressBusy ? 'Saving...' : 'Save address'}
                  </button>
                </div>
              )}
            </section>

            <section className="checkout-card" aria-labelledby="notes-title">
              <h2 id="notes-title">Order notes</h2>
              <textarea value={notes} onChange={(event) => setNotes(event.target.value)} placeholder="Optional notes for the restaurant" />
            </section>
          </div>

          <aside className="checkout-summary">
            {createdOrder ? (
              <>
                <h2>Backend-confirmed order</h2>
                <dl>
                  <div><dt>Order ID</dt><dd>{createdOrder.id}</dd></div>
                  <div><dt>Subtotal</dt><dd>{formatCurrency(createdOrder.subtotal)}</dd></div>
                  <div><dt>Delivery fee</dt><dd>{formatCurrency(createdOrder.delivery_fee)}</dd></div>
                  <div className="checkout-total"><dt>Total</dt><dd>{formatCurrency(createdOrder.total)}</dd></div>
                </dl>
                <p className="checkout-warning">Order created. A payment failure can be retried without creating another order.</p>
              </>
            ) : (
              <p>Totals will be confirmed when the order is created.</p>
            )}

            <label className="payment-method">
              Payment method
              <select value={method} onChange={(event) => setMethod(event.target.value)}>
                <option value="cash_on_delivery">Cash on delivery</option>
              </select>
            </label>
            <button
              className="button button-primary checkout-submit"
              type="submit"
              disabled={busy || cartBlocksCheckout || catalogStatus !== 'success'}
            >
              {busy
                ? 'Processing...'
                : createdOrder
                  ? 'Retry Payment'
                  : 'Create Order & Payment'}
            </button>
          </aside>
        </form>
      )}
    </section>
  )
}

export default Checkout
