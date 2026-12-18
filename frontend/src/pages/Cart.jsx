import { Link } from 'react-router-dom'
import { useCart } from '../context/useCart.js'
import '../styles/cart.css'

const currencyFormatter = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
})

function formatCurrency(cents) {
  return currencyFormatter.format(cents / 100)
}

function Cart() {
  const {
    cartItems,
    unresolvedCartItems,
    totalQuantity,
    subtotalCents,
    persistenceError,
    catalogStatus,
    catalogError,
    retryCatalog,
    removeFromCart,
    updateQuantity,
  } = useCart()

  return (
    <section className="cart-page" aria-labelledby="cart-title">
      <header className="cart-header">
        <p className="eyebrow">Your selection</p>
        <h1 id="cart-title">Shopping Cart</h1>
      </header>

      {persistenceError && (
        <p className="cart-storage-warning" role="status">
          Your cart is available for this visit, but could not be saved in this browser.
        </p>
      )}

      {totalQuantity > 0 && catalogStatus === 'loading' && (
        <section className="cart-empty" role="status">
          <h2>Loading your saved cart</h2>
          <p>Your saved items are being matched with the current menu.</p>
        </section>
      )}

      {totalQuantity > 0 && catalogStatus === 'error' && (
        <section className="cart-empty" role="alert">
          <h2>Could not load your saved items</h2>
          <p>{catalogError}</p>
          <button className="button button-primary" type="button" onClick={retryCatalog}>
            Try Again
          </button>
        </section>
      )}

      {totalQuantity === 0 ? (
        <section className="cart-empty" aria-labelledby="cart-empty-title">
          <p className="cart-empty-mark" aria-hidden="true">Y</p>
          <h2 id="cart-empty-title">Your cart is waiting for something delicious</h2>
          <p>Explore the menu and add a dish to get started.</p>
          <Link className="button button-primary" to="/menu">
            Browse the Menu
          </Link>
        </section>
      ) : catalogStatus === 'success' ? (
        <div className="cart-layout">
          <section className="cart-items" aria-label="Items in your cart">
            {cartItems.map((item) => (
              <article className="cart-item" key={item.cart_key}>
                <Link
                  className="cart-item-image"
                  to={`/menu/${item.route_id}`}
                  aria-label={`View details for ${item.name}`}
                >
                  <img
                    src={item.image_url || '/restaurant-fallback.svg'}
                    alt=""
                    loading="lazy"
                    onError={(event) => {
                      event.currentTarget.onerror = null
                      event.currentTarget.src = '/restaurant-fallback.svg'
                    }}
                  />
                </Link>

                <div className="cart-item-info">
                  <p className="cart-item-category">
                    {item.category_name || 'Category unavailable'}
                  </p>
                  <h2><Link to={`/menu/${item.route_id}`}>{item.name}</Link></h2>
                  <p className="cart-unit-price">{formatCurrency(item.unitPriceCents)} each</p>
                  {!item.is_available && (
                    <p className="food-card-unavailable" role="status">
                      Currently unavailable
                    </p>
                  )}
                  <div className="cart-item-actions">
                    <div className="quantity-control" aria-label={`Quantity for ${item.name}`}>
                      <button
                        type="button"
                        aria-label={`Decrease ${item.name} quantity`}
                        disabled={item.quantity <= 1}
                        onClick={() => updateQuantity(item.cart_key, item.quantity - 1)}
                      >
                        &minus;
                      </button>
                      <span aria-live="polite">{item.quantity}</span>
                      <button
                        type="button"
                        aria-label={`Increase ${item.name} quantity`}
                        onClick={() => updateQuantity(item.cart_key, item.quantity + 1)}
                      >
                        +
                      </button>
                    </div>
                    <button
                      className="cart-remove-button"
                      type="button"
                      aria-label={`Remove ${item.name} from cart`}
                      onClick={() => removeFromCart(item.cart_key)}
                    >
                      Remove
                    </button>
                  </div>
                </div>

                <p className="cart-line-total" aria-label={`Line total ${formatCurrency(item.lineTotalCents)}`}>
                  {formatCurrency(item.lineTotalCents)}
                </p>
              </article>
            ))}

            {unresolvedCartItems.map((item) => (
              <article className="cart-unresolved-item" key={item.itemId}>
                <div>
                  <h2>Saved menu item unavailable</h2>
                  <p>
                    This saved item is not in the current menu. It remains in your cart
                    until you remove it.
                  </p>
                  <p>Quantity: {item.quantity}</p>
                </div>
                <button
                  className="cart-remove-button"
                  type="button"
                  onClick={() => removeFromCart(item.itemId)}
                >
                  Remove
                </button>
              </article>
            ))}

            <Link className="cart-continue-link" to="/menu">
              <span aria-hidden="true">&larr;</span> Continue Shopping
            </Link>
          </section>

          <aside className="cart-summary" aria-labelledby="cart-summary-title">
            <h2 id="cart-summary-title">Order Summary</h2>
            <p className="cart-summary-count">
              Items <span>{totalQuantity}</span>
            </p>
            <div className="cart-summary-total">
              <span>Subtotal</span>
              <strong>{formatCurrency(subtotalCents)}</strong>
            </div>
            <p className="cart-summary-note">
              Taxes, delivery, and checkout are not included. Unmatched saved items
              are excluded from the subtotal.
            </p>
            <Link className="button button-primary cart-checkout-button" to="/checkout">
              Proceed to Checkout
            </Link>
          </aside>
        </div>
      ) : null}
    </section>
  )
}

export default Cart
